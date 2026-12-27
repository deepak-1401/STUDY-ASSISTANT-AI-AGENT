from core.database import (
    get_db_transaction,
    get_quiz_questions_by_result,
    save_quiz_questions,
    save_topic,
    save_session,
)
from services.progress_service import classify_mastery, recalculate_topic_mastery


def log_learning_roadmap(topic: str, roadmap: str) -> int:
    return save_topic(topic, roadmap)


def log_teacher_session(concept: str, explanation: str) -> int:
    return save_session(concept, explanation)


def log_completed_quiz(
    topic: str,
    difficulty: str,
    evaluation: dict,
    student_id: int = 1,
    subject_id: int | None = None,
) -> int:
    """
    Atomically saves:
      1. Summary row in `quiz_results`
      2. Each individual MCQ & student answer in `quiz_questions`
      3. Dynamically recalculated mastery score & status in `topic_mastery`
         (accuracy + difficulty weights + recency decay)
    """
    clean_topic = (topic or "").strip()
    score = evaluation["score"]
    total = evaluation["total"]
    percentage = evaluation["percentage"]
    details = evaluation.get("details", [])

    with get_db_transaction() as (_, cursor):
        # 1. Insert quiz summary
        cursor.execute(
            "INSERT INTO quiz_results (topic, score, total, percentage) VALUES (?, ?, ?, ?)",
            (clean_topic, score, total, percentage),
        )
        quiz_result_id = cursor.lastrowid

        # 2. Insert individual questions with per-question difficulty preserved
        save_quiz_questions(
            quiz_result_id=quiz_result_id,
            topic=clean_topic,
            items=details,
            default_difficulty=difficulty,
            cursor=cursor,
        )

        # 3. Dynamically recalculate & upsert topic_mastery immediately
        recalculate_topic_mastery(
            topic_name=clean_topic,
            student_id=student_id,
            subject_id=subject_id,
            cursor=cursor,
        )

        return quiz_result_id


def fetch_quiz_details(quiz_result_id: int) -> list[dict]:
    """Returns individual MCQ attempt rows for a saved quiz result."""
    return get_quiz_questions_by_result(quiz_result_id)


def _classify_mastery(score: float) -> str:
    """Backward-compatible wrapper around progress_service.classify_mastery."""
    return classify_mastery(score)


def _format_history_rows(
    topics: list[dict],
    sessions: list[dict],
    quizzes: list[dict],
    include_content: bool = False,
) -> dict:
    return {
        "topics": [
            {
                "id": t["id"],
                "topic": t["topic"],
                "created_at": str(t["created_at"]),
                **({"content": t["roadmap"]} if include_content else {}),
            }
            for t in topics
        ],
        "sessions": [
            {
                "id": s["id"],
                "concept": s["concept"],
                "created_at": str(s["created_at"]),
                **({"content": s["explanation"]} if include_content else {}),
            }
            for s in sessions
        ],
        "quizzes": [
            {
                "id": q["id"],
                "topic": q["topic"],
                "score": q["score"],
                "total": q["total"],
                "percentage": float(q["percentage"]),
                "created_at": str(q["created_at"]),
            }
            for q in quizzes
        ],
    }


def fetch_history_index(limit: int | None = None) -> dict:
    """Returns lightweight history metadata without LONGTEXT content blobs."""
    limit_clause = " LIMIT ?" if limit is not None else ""
    params = (limit,) if limit is not None else ()

    with get_db_transaction(dictionary=True) as (_, cursor):
        cursor.execute(
            f"SELECT id, topic, created_at FROM topics ORDER BY id DESC{limit_clause}",
            params,
        )
        topics = cursor.fetchall()

        cursor.execute(
            f"SELECT id, concept, created_at FROM sessions ORDER BY id DESC{limit_clause}",
            params,
        )
        sessions = cursor.fetchall()

        cursor.execute(
            f"SELECT id, topic, score, total, percentage, created_at FROM quiz_results ORDER BY id DESC{limit_clause}",
            params,
        )
        quizzes = cursor.fetchall()

    return _format_history_rows(topics, sessions, quizzes, include_content=False)


def fetch_topic_content(topic_id: int) -> str:
    """Lazy-loads the full roadmap markdown for a single topic record."""
    with get_db_transaction(dictionary=True) as (_, cursor):
        cursor.execute("SELECT roadmap FROM topics WHERE id = ?", (topic_id,))
        row = cursor.fetchone()
        return row["roadmap"] if row else ""


def fetch_session_content(session_id: int) -> str:
    """Lazy-loads the full explanation markdown for a single session record."""
    with get_db_transaction(dictionary=True) as (_, cursor):
        cursor.execute("SELECT explanation FROM sessions WHERE id = ?", (session_id,))
        row = cursor.fetchone()
        return row["explanation"] if row else ""


def fetch_history_bundle() -> dict:
    """Returns formatted history lists matching what History_UI and Dashboard_UI expect."""
    with get_db_transaction(dictionary=True) as (_, cursor):
        cursor.execute(
            "SELECT id, topic, roadmap, created_at FROM topics ORDER BY id DESC"
        )
        topics = cursor.fetchall()

        cursor.execute(
            "SELECT id, concept, explanation, created_at FROM sessions ORDER BY id DESC"
        )
        sessions = cursor.fetchall()

        cursor.execute(
            "SELECT id, topic, score, total, percentage, created_at FROM quiz_results ORDER BY id DESC"
        )
        quizzes = cursor.fetchall()

    return _format_history_rows(topics, sessions, quizzes, include_content=True)