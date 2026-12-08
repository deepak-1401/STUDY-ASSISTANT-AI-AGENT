from core.database import get_db_transaction


def get_topic_mastery(student_id: int = 1) -> list[dict]:
    with get_db_transaction(dictionary=True) as (_, cursor):
        cursor.execute(
            """
            SELECT topic_name, attempts_count, correct_answers,
                   total_questions, mastery_score, status, last_practiced
            FROM topic_mastery
            WHERE student_id = %s
            ORDER BY mastery_score ASC
            """,
            (student_id,),
        )
        return cursor.fetchall()


def get_weak_topics(student_id: int = 1, threshold: float = 60.0) -> list[dict]:
    with get_db_transaction(dictionary=True) as (_, cursor):
        cursor.execute(
            """
            SELECT topic_name AS topic,
                   ROUND(mastery_score, 1) AS avg_score,
                   attempts_count AS attempts,
                   status
            FROM topic_mastery
            WHERE student_id = %s AND mastery_score < %s
            ORDER BY mastery_score ASC
            """,
            (student_id, threshold),
        )
        return cursor.fetchall()


def get_dashboard_summary(student_id: int = 1) -> dict:
    with get_db_transaction(dictionary=True) as (_, cursor):
        cursor.execute("SELECT COUNT(*) AS cnt FROM topics")
        roadmaps_count = cursor.fetchone()["cnt"]

        cursor.execute("SELECT COUNT(*) AS cnt FROM sessions")
        notes_count = cursor.fetchone()["cnt"]

        cursor.execute(
            "SELECT COUNT(*) AS cnt, COALESCE(ROUND(AVG(percentage), 1), 0) AS avg_pct FROM quiz_results"
        )
        quiz_stats = cursor.fetchone()

    weak_topics = get_weak_topics(student_id=student_id, threshold=60.0)
    return {
        "roadmaps_count": roadmaps_count,
        "notes_count": notes_count,
        "quizzes_taken": quiz_stats["cnt"],
        "avg_quiz_score": float(quiz_stats["avg_pct"]),
        "weak_topics": weak_topics,
    }