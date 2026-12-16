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


def _fetch_weak_topics(cursor, student_id: int, threshold: float) -> list[dict]:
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


def get_weak_topics(student_id: int = 1, threshold: float = 60.0) -> list[dict]:
    with get_db_transaction(dictionary=True) as (_, cursor):
        return _fetch_weak_topics(cursor, student_id, threshold)


def get_dashboard_summary(student_id: int = 1) -> dict:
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
        weak_topics = _fetch_weak_topics(cursor, student_id=student_id, threshold=60.0)

    return {
        "roadmaps_count": stats["roadmaps_count"],
        "notes_count": stats["notes_count"],
        "quizzes_taken": stats["quizzes_taken"],
        "avg_quiz_score": float(stats["avg_quiz_score"]),
        "weak_topics": weak_topics,
    }