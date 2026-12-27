from datetime import datetime
import math
from core.database import (
    get_db_transaction,
    get_quiz_questions_by_topic,
    upsert_topic_mastery,
)
from services.profile_service import (
    compute_days_until_exam,
    format_exam_countdown,
    get_student_profile,
)

# Difficulty weights used in dynamic mastery calculation
DIFFICULTY_WEIGHTS: dict[str, float] = {
    "Easy": 1.0,
    "Medium": 1.5,
    "Hard": 2.0,
}

# Half-life (in days) for per-question recency weighting
RECENCY_HALF_LIFE_DAYS = 30.0

# Mild staleness decay rate on days since last practice (floored to 75%)
STALENESS_DECAY_RATE = 0.005
STALENESS_FLOOR = 0.75

# Strict Phase 6 classification thresholds
WEAK_MASTERY_THRESHOLD = 50.0
IMPROVING_MASTERY_THRESHOLD = 70.0
STRONG_MASTERY_THRESHOLD = 85.0


def classify_mastery(score: float) -> str:
    """
    Classifies a topic mastery score (0-100):
      - Weak:      < 50%
      - Improving: 50-69.99%
      - Good:      70-84.99%
      - Strong:    >= 85%
    """
    val = float(score)
    if val >= STRONG_MASTERY_THRESHOLD:
        return "Strong"
    if val >= IMPROVING_MASTERY_THRESHOLD:
        return "Good"
    if val >= WEAK_MASTERY_THRESHOLD:
        return "Improving"
    return "Weak"


def _parse_timestamp(value: str | datetime | None, fallback: datetime) -> datetime:
    if isinstance(value, datetime):
        return value
    if not value:
        return fallback
    text = str(value).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(text[:19], fmt)
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return fallback


def calculate_mastery_score(
    question_rows: list[dict],
    reference_time: datetime | None = None,
) -> float:
    """
    Computes dynamic topic mastery (0.0-100.0) combining:
      1. Question correctness (accuracy)
      2. Difficulty weight (Easy=1.0, Medium=1.5, Hard=2.0)
      3. Exponential recency decay (30-day half-life per question +
         gentle staleness decay since most recent practice, floored at 75%)
    """
    if not question_rows:
        return 0.0

    now = reference_time or datetime.now()
    weighted_correct = 0.0
    total_weight = 0.0
    min_age_days: float | None = None

    for row in question_rows:
        raw_diff = str(row.get("difficulty") or "Medium").strip().title()
        diff_weight = DIFFICULTY_WEIGHTS.get(raw_diff, DIFFICULTY_WEIGHTS["Medium"])

        ts = _parse_timestamp(row.get("created_at"), fallback=now)
        age_days = max(0.0, (now - ts).total_seconds() / 86400.0)
        if min_age_days is None or age_days < min_age_days:
            min_age_days = age_days

        recency_weight = 0.5 ** (age_days / RECENCY_HALF_LIFE_DAYS)
        combined_weight = diff_weight * recency_weight
        is_correct = 1.0 if row.get("is_correct") else 0.0

        weighted_correct += combined_weight * is_correct
        total_weight += combined_weight

    if total_weight <= 0.0:
        return 0.0

    base_score = (weighted_correct / total_weight) * 100.0
    staleness = max(
        STALENESS_FLOOR,
        math.exp(-STALENESS_DECAY_RATE * (min_age_days or 0.0)),
    )
    return round(max(0.0, min(100.0, base_score * staleness)), 2)


def _compute_and_upsert_mastery(
    cursor,
    topic_name: str,
    student_id: int = 1,
    subject_id: int | None = None,
    reference_time: datetime | None = None,
) -> dict:
    questions = get_quiz_questions_by_topic(topic_name, cursor=cursor)
    total_questions = len(questions)
    correct_answers = sum(1 for q in questions if q.get("is_correct"))
    attempts_count = len({q["quiz_result_id"] for q in questions if q.get("quiz_result_id") is not None})
    mastery_score = calculate_mastery_score(questions, reference_time=reference_time)
    status = classify_mastery(mastery_score)
    last_practiced = questions[-1].get("created_at") if questions else None

    row_id = upsert_topic_mastery(
        student_id=student_id,
        topic_name=topic_name,
        attempts_count=attempts_count,
        correct_answers=correct_answers,
        total_questions=total_questions,
        mastery_score=mastery_score,
        status=status,
        subject_id=subject_id,
        last_practiced=last_practiced,
        cursor=cursor,
    )

    return {
        "id": row_id,
        "student_id": student_id,
        "subject_id": subject_id,
        "topic_name": topic_name,
        "attempts_count": attempts_count,
        "correct_answers": correct_answers,
        "total_questions": total_questions,
        "mastery_score": mastery_score,
        "status": status,
        "last_practiced": last_practiced,
    }


def recalculate_topic_mastery(
    topic_name: str,
    student_id: int = 1,
    subject_id: int | None = None,
    cursor=None,
    reference_time: datetime | None = None,
) -> dict:
    """Recalculates and persists dynamic mastery for a single topic."""
    clean_topic = (topic_name or "").strip()
    if cursor is not None:
        return _compute_and_upsert_mastery(
            cursor=cursor,
            topic_name=clean_topic,
            student_id=student_id,
            subject_id=subject_id,
            reference_time=reference_time,
        )
    with get_db_transaction() as (_, tx_cursor):
        return _compute_and_upsert_mastery(
            cursor=tx_cursor,
            topic_name=clean_topic,
            student_id=student_id,
            subject_id=subject_id,
            reference_time=reference_time,
        )


def recalculate_all_mastery(
    student_id: int = 1,
    reference_time: datetime | None = None,
) -> list[dict]:
    """Recalculates mastery scores across all topics that have logged quiz questions."""
    results: list[dict] = []
    with get_db_transaction(dictionary=True) as (_, cursor):
        cursor.execute("SELECT DISTINCT topic FROM quiz_questions ORDER BY topic ASC")
        topics = [row["topic"] for row in cursor.fetchall()]
        for topic_name in topics:
            results.append(
                _compute_and_upsert_mastery(
                    cursor=cursor,
                    topic_name=topic_name,
                    student_id=student_id,
                    subject_id=None,
                    reference_time=reference_time,
                )
            )
    return results


def link_topic_to_subject(
    topic_name: str,
    subject_id: int | None,
    student_id: int = 1,
) -> bool:
    """Associates (or unlinks) a tracked topic_mastery record with a subject."""
    with get_db_transaction() as (_, cursor):
        cursor.execute(
            """
            UPDATE topic_mastery
            SET subject_id = ?
            WHERE student_id = ? AND topic_name = ?
            """,
            (subject_id, student_id, topic_name),
        )
        return cursor.rowcount > 0


def get_topic_mastery(student_id: int = 1) -> list[dict]:
    """Returns all tracked topic mastery rows enriched with subject name."""
    with get_db_transaction(dictionary=True) as (_, cursor):
        cursor.execute(
            """
            SELECT tm.id,
                   tm.student_id,
                   tm.subject_id,
                   s.name AS subject_name,
                   tm.topic_name,
                   tm.attempts_count,
                   tm.correct_answers,
                   tm.total_questions,
                   ROUND(tm.mastery_score, 1) AS mastery_score,
                   tm.status,
                   tm.last_practiced
            FROM topic_mastery tm
            LEFT JOIN subjects s ON s.id = tm.subject_id
            WHERE tm.student_id = ?
            ORDER BY tm.mastery_score ASC, tm.topic_name COLLATE NOCASE ASC
            """,
            (student_id,),
        )
        return cursor.fetchall()


def _fetch_subject_mastery(cursor, student_id: int) -> list[dict]:
    cursor.execute(
        """
        SELECT s.id,
               s.name,
               s.exam_date,
               COUNT(tm.id) AS topics_count,
               COALESCE(SUM(tm.attempts_count), 0) AS total_attempts,
               COALESCE(ROUND(AVG(tm.mastery_score), 1), 0.0) AS mastery_score,
               COALESCE(SUM(CASE WHEN tm.id IS NOT NULL AND tm.mastery_score < ? THEN 1 ELSE 0 END), 0) AS weak_count
        FROM subjects s
        LEFT JOIN topic_mastery tm
               ON tm.subject_id = s.id AND tm.student_id = s.student_id
        WHERE s.student_id = ?
        GROUP BY s.id, s.name, s.exam_date
        ORDER BY
            CASE WHEN s.exam_date IS NULL OR s.exam_date = '' THEN 1 ELSE 0 END ASC,
            s.exam_date ASC,
            s.name COLLATE NOCASE ASC
        """,
        (WEAK_MASTERY_THRESHOLD, student_id),
    )
    rows = cursor.fetchall()
    for row in rows:
        days_left = compute_days_until_exam(row.get("exam_date"))
        row["days_until_exam"] = days_left
        row["exam_countdown"] = format_exam_countdown(days_left)
        row["mastery_score"] = float(row.get("mastery_score") or 0.0)
        row["status"] = classify_mastery(row["mastery_score"]) if row["topics_count"] > 0 else "Unassessed"
    return rows


def get_subject_mastery(student_id: int = 1) -> list[dict]:
    """Returns subject-level mastery aggregates with upcoming exam countdowns."""
    with get_db_transaction(dictionary=True) as (_, cursor):
        return _fetch_subject_mastery(cursor, student_id)


def _fetch_weak_topics(cursor, student_id: int, threshold: float) -> list[dict]:
    cursor.execute(
        """
        SELECT tm.topic_name AS topic,
               ROUND(tm.mastery_score, 1) AS avg_score,
               ROUND(tm.mastery_score, 1) AS mastery_score,
               tm.attempts_count AS attempts,
               tm.status,
               tm.subject_id,
               s.name AS subject_name,
               tm.last_practiced
        FROM topic_mastery tm
        LEFT JOIN subjects s ON s.id = tm.subject_id
        WHERE tm.student_id = ? AND tm.mastery_score < ?
        ORDER BY tm.mastery_score ASC
        """,
        (student_id, threshold),
    )
    return cursor.fetchall()


def get_weak_topics(student_id: int = 1, threshold: float = WEAK_MASTERY_THRESHOLD) -> list[dict]:
    """Returns topics whose dynamic mastery score is strictly below threshold (default 50%)."""
    with get_db_transaction(dictionary=True) as (_, cursor):
        return _fetch_weak_topics(cursor, student_id, threshold)


def get_dashboard_summary(student_id: int = 1) -> dict:
    """Aggregates KPI stats, profile metadata, subject mastery, weak topics, and topic mastery."""
    profile = get_student_profile(student_id)
    with get_db_transaction(dictionary=True) as (_, cursor):
        cursor.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM topics) AS roadmaps_count,
                (SELECT COUNT(*) FROM sessions) AS notes_count,
                COUNT(*) AS quizzes_taken,
                COALESCE(ROUND(AVG(percentage), 1), 0) AS avg_quiz_score
            FROM quiz_results
            """
        )
        stats = cursor.fetchone()
        weak_topics = _fetch_weak_topics(cursor, student_id=student_id, threshold=WEAK_MASTERY_THRESHOLD)
        subjects = _fetch_subject_mastery(cursor, student_id=student_id)
        cursor.execute(
            """
            SELECT tm.id,
                   tm.subject_id,
                   s.name AS subject_name,
                   tm.topic_name,
                   tm.attempts_count,
                   tm.correct_answers,
                   tm.total_questions,
                   ROUND(tm.mastery_score, 1) AS mastery_score,
                   tm.status,
                   tm.last_practiced
            FROM topic_mastery tm
            LEFT JOIN subjects s ON s.id = tm.subject_id
            WHERE tm.student_id = ?
            ORDER BY tm.mastery_score ASC, tm.topic_name COLLATE NOCASE ASC
            """,
            (student_id,),
        )
        topic_mastery = cursor.fetchall()

    overall_mastery = (
        round(sum(float(t["mastery_score"]) for t in topic_mastery) / len(topic_mastery), 1)
        if topic_mastery
        else 0.0
    )
    breakdown = {"Weak": 0, "Improving": 0, "Good": 0, "Strong": 0}
    for t in topic_mastery:
        label = t["status"]
        if label in breakdown:
            breakdown[label] += 1

    return {
        "roadmaps_count": stats["roadmaps_count"],
        "notes_count": stats["notes_count"],
        "quizzes_taken": stats["quizzes_taken"],
        "avg_quiz_score": float(stats["avg_quiz_score"]),
        "overall_mastery": overall_mastery,
        "mastery_breakdown": breakdown,
        "weak_topics": weak_topics,
        "subjects": subjects,
        "topic_mastery": topic_mastery,
        "profile": profile,
    }
