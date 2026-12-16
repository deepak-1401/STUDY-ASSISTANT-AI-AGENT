from core.database import get_db_transaction


def get_student_profile(student_id: int = 1) -> dict:
    with get_db_transaction(dictionary=True) as (_, cursor):
        cursor.execute(
            "SELECT * FROM student_profile WHERE id = ?",
            (student_id,),
        )
        row = cursor.fetchone()
        return row or {
            "id": 1,
            "name": "Student",
            "learning_level": "Beginner",
            "learning_goals": "",
            "preferred_style": "Step-by-step with examples",
            "daily_study_hours": 1.0,
            "preferred_difficulty": "Medium",
        }


def update_student_profile(
    student_id: int = 1,
    name: str = "Student",
    learning_level: str = "Beginner",
    learning_goals: str = "",
    daily_study_hours: float = 1.0,
    preferred_difficulty: str = "Medium",
) -> None:
    with get_db_transaction() as (_, cursor):
        cursor.execute(
            """
            UPDATE student_profile
            SET name = ?,
                learning_level = ?,
                learning_goals = ?,
                daily_study_hours = ?,
                preferred_difficulty = ?,
                updated_at = datetime('now', 'localtime')
            WHERE id = ?
            """,
            (
                name,
                learning_level,
                learning_goals,
                daily_study_hours,
                preferred_difficulty,
                student_id,
            ),
        )