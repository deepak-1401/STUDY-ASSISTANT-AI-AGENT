from core.database import (
    get_db_transaction,
    save_topic,
    save_session,
    get_all_topics,
    get_all_sessions,
    get_quiz_results,
)


def log_learning_roadmap(topic: str, roadmap: str) -> int:
    return save_topic(topic, roadmap)


def log_teacher_session(concept: str, explanation: str) -> int:
    return save_session(concept, explanation)


def log_completed_quiz(
    topic: str,
    difficulty: str,
    evaluation: dict,
    student_id: int = 1,
) -> int:
    """
    Atomically saves:
      1. Summary row in `quiz_results`
      2. Each individual MCQ & student answer in `quiz_questions`
      3. Updated cumulative accuracy & status in `topic_mastery`
    """
    score = evaluation["score"]
    total = evaluation["total"]
    percentage = evaluation["percentage"]
    details = evaluation.get("details", [])

    with get_db_transaction() as (_, cursor):
        # 1. Insert quiz summary
        cursor.execute(
            "INSERT INTO quiz_results (topic, score, total, percentage) VALUES (%s, %s, %s, %s)",
            (topic, score, total, percentage),
        )
        quiz_result_id = cursor.lastrowid

        # 2. Insert individual questions
        for item in details:
            cursor.execute(
                """
                INSERT INTO quiz_questions (
                    quiz_result_id, topic, difficulty, question_text,
                    option_a, option_b, option_c, option_d,
                    correct_answer, user_answer, is_correct, explanation
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    quiz_result_id,
                    topic,
                    difficulty,
                    item["question"],
                    item["option_a"],
                    item["option_b"],
                    item["option_c"],
                    item["option_d"],
                    item["correct_answer"],
                    item["user_answer"],
                    item["is_correct"],
                    item["explanation"],
                ),
            )

        # 3. Upsert topic_mastery for Phase 6 analytics
        cursor.execute(
            """
            SELECT id, attempts_count, correct_answers, total_questions
            FROM topic_mastery
            WHERE student_id = %s AND topic_name = %s
            """,
            (student_id, topic),
        )
        existing = cursor.fetchone()

        if existing:
            row_id, attempts, prev_correct, prev_total = existing
            new_attempts = attempts + 1
            new_correct = prev_correct + score
            new_total = prev_total + total
            mastery = round((new_correct / new_total) * 100, 2) if new_total > 0 else 0.0
            status = _classify_mastery(mastery)
            cursor.execute(
                """
                UPDATE topic_mastery
                SET attempts_count = %s,
                    correct_answers = %s,
                    total_questions = %s,
                    mastery_score = %s,
                    status = %s
                WHERE id = %s
                """,
                (new_attempts, new_correct, new_total, mastery, status, row_id),
            )
        else:
            mastery = round((score / total) * 100, 2) if total > 0 else 0.0
            status = _classify_mastery(mastery)
            cursor.execute(
                """
                INSERT INTO topic_mastery (
                    student_id, topic_name, attempts_count,
                    correct_answers, total_questions, mastery_score, status
                ) VALUES (%s, %s, 1, %s, %s, %s, %s)
                """,
                (student_id, topic, score, total, mastery, status),
            )

        return quiz_result_id


def _classify_mastery(score: float) -> str:
    if score >= 80:
        return "Strong"
    if score >= 65:
        return "Good"
    if score >= 50:
        return "Improving"
    return "Weak"


def fetch_history_bundle() -> dict:
    """Returns formatted history lists matching what History_UI and Dashboard_UI expect."""
    topics = get_all_topics()
    sessions = get_all_sessions()
    quizzes = get_quiz_results()

    return {
        "topics": [
            {
                "id": t["id"],
                "topic": t["topic"],
                "created_at": str(t["created_at"]),
                "content": t["roadmap"],
            }
            for t in topics
        ],
        "sessions": [
            {
                "id": s["id"],
                "concept": s["concept"],
                "created_at": str(s["created_at"]),
                "content": s["explanation"],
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