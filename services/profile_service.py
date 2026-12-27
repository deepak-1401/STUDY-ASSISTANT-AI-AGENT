from datetime import date, datetime
from core.database import get_db_transaction

LEARNING_LEVELS = ("Beginner", "Intermediate", "Exam Prep")
DIFFICULTY_LEVELS = ("Easy", "Medium", "Hard")
PREFERRED_STYLES = (
    "Step-by-step with examples",
    "Concise summary & bullet points",
    "Analogy-first intuition",
    "Formal & rigorous",
    "Exam-focused key points",
)


def _default_profile(student_id: int = 1) -> dict:
    return {
        "id": student_id,
        "name": "Student",
        "learning_level": "Beginner",
        "learning_goals": "",
        "preferred_style": PREFERRED_STYLES[0],
        "daily_study_hours": 1.0,
        "preferred_difficulty": "Medium",
    }


def _normalize_exam_date(exam_date: str | None) -> str | None:
    if exam_date is None:
        return None
    cleaned = exam_date.strip()
    if not cleaned:
        return None
    try:
        parsed = datetime.strptime(cleaned, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValueError("Exam date must be in YYYY-MM-DD format.") from exc
    return parsed.isoformat()


def compute_days_until_exam(exam_date: str | None, today: date | None = None) -> int | None:
    """Returns integer days until exam_date (negative if past), or None if unset."""
    if not exam_date:
        return None
    try:
        target = datetime.strptime(str(exam_date).strip()[:10], "%Y-%m-%d").date()
    except ValueError:
        return None
    ref = today or date.today()
    return (target - ref).days


def format_exam_countdown(days_left: int | None) -> str:
    if days_left is None:
        return "No exam date"
    if days_left == 0:
        return "Today"
    if days_left == 1:
        return "1 day left"
    if days_left > 1:
        return f"{days_left} days left"
    overdue = abs(days_left)
    return "1 day ago" if overdue == 1 else f"{overdue} days ago"


def get_student_profile(student_id: int = 1) -> dict:
    with get_db_transaction(dictionary=True) as (_, cursor):
        cursor.execute(
            "SELECT * FROM student_profile WHERE id = ?",
            (student_id,),
        )
        row = cursor.fetchone()
        if row is None:
            return _default_profile(student_id)
        if not row.get("preferred_style"):
            row["preferred_style"] = PREFERRED_STYLES[0]
        if row.get("learning_goals") is None:
            row["learning_goals"] = ""
        if row.get("daily_study_hours") is None:
            row["daily_study_hours"] = 1.0
        if not row.get("preferred_difficulty"):
            row["preferred_difficulty"] = "Medium"
        return row


def update_student_profile(
    student_id: int = 1,
    name: str = "Student",
    learning_level: str = "Beginner",
    learning_goals: str = "",
    preferred_style: str | None = None,
    daily_study_hours: float = 1.0,
    preferred_difficulty: str = "Medium",
) -> dict:
    """Validates and updates (or inserts) the student profile, returning the saved row."""
    clean_name = (name or "").strip() or "Student"
    clean_level = learning_level if learning_level in LEARNING_LEVELS else "Beginner"
    clean_diff = preferred_difficulty if preferred_difficulty in DIFFICULTY_LEVELS else "Medium"
    clean_goals = (learning_goals or "").strip()

    try:
        hours = float(daily_study_hours)
    except (TypeError, ValueError) as exc:
        raise ValueError("Daily study hours must be a valid number.") from exc
    if hours <= 0 or hours > 24:
        raise ValueError("Daily study hours must be between 0.25 and 24.")
    clean_hours = round(hours, 2)

    with get_db_transaction(dictionary=True) as (_, cursor):
        cursor.execute(
            "SELECT id, preferred_style FROM student_profile WHERE id = ?",
            (student_id,),
        )
        existing = cursor.fetchone()

        if existing:
            clean_style = (
                (preferred_style or "").strip()
                or existing.get("preferred_style")
                or PREFERRED_STYLES[0]
            )
            cursor.execute(
                """
                UPDATE student_profile
                SET name = ?,
                    learning_level = ?,
                    learning_goals = ?,
                    preferred_style = ?,
                    daily_study_hours = ?,
                    preferred_difficulty = ?,
                    updated_at = datetime('now', 'localtime')
                WHERE id = ?
                """,
                (
                    clean_name,
                    clean_level,
                    clean_goals,
                    clean_style,
                    clean_hours,
                    clean_diff,
                    student_id,
                ),
            )
        else:
            clean_style = (preferred_style or "").strip() or PREFERRED_STYLES[0]
            cursor.execute(
                """
                INSERT INTO student_profile (
                    id, name, learning_level, learning_goals,
                    preferred_style, daily_study_hours, preferred_difficulty,
                    updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now', 'localtime'))
                """,
                (
                    student_id,
                    clean_name,
                    clean_level,
                    clean_goals,
                    clean_style,
                    clean_hours,
                    clean_diff,
                ),
            )

        cursor.execute("SELECT * FROM student_profile WHERE id = ?", (student_id,))
        return cursor.fetchone()


def add_subject(
    name: str,
    exam_date: str | None = None,
    student_id: int = 1,
) -> int:
    """Adds a subject with an optional YYYY-MM-DD exam date for the student."""
    clean_name = (name or "").strip()
    if not clean_name:
        raise ValueError("Subject name cannot be empty.")
    clean_date = _normalize_exam_date(exam_date)

    with get_db_transaction() as (_, cursor):
        cursor.execute(
            """
            INSERT INTO subjects (student_id, name, exam_date)
            VALUES (?, ?, ?)
            """,
            (student_id, clean_name, clean_date),
        )
        return cursor.lastrowid


def get_subjects(student_id: int = 1) -> list[dict]:
    """Lists all subjects for a student ordered by soonest exam date, with countdown metadata."""
    today = date.today()
    with get_db_transaction(dictionary=True) as (_, cursor):
        cursor.execute(
            """
            SELECT id, student_id, name, exam_date, created_at
            FROM subjects
            WHERE student_id = ?
            ORDER BY
                CASE WHEN exam_date IS NULL OR exam_date = '' THEN 1 ELSE 0 END ASC,
                exam_date ASC,
                name COLLATE NOCASE ASC
            """,
            (student_id,),
        )
        rows = cursor.fetchall()

    for row in rows:
        days_left = compute_days_until_exam(row.get("exam_date"), today=today)
        row["days_until_exam"] = days_left
        row["exam_countdown"] = format_exam_countdown(days_left)
    return rows


def update_subject(
    subject_id: int,
    name: str,
    exam_date: str | None = None,
    student_id: int = 1,
) -> bool:
    """Updates an existing subject's name and optional exam date."""
    clean_name = (name or "").strip()
    if not clean_name:
        raise ValueError("Subject name cannot be empty.")
    clean_date = _normalize_exam_date(exam_date)

    with get_db_transaction() as (_, cursor):
        cursor.execute(
            """
            UPDATE subjects
            SET name = ?, exam_date = ?
            WHERE id = ? AND student_id = ?
            """,
            (clean_name, clean_date, subject_id, student_id),
        )
        return cursor.rowcount > 0


def delete_subject(subject_id: int, student_id: int = 1) -> bool:
    """Deletes a subject (linked topic_mastery rows are preserved with subject_id=NULL)."""
    with get_db_transaction() as (_, cursor):
        cursor.execute(
            "DELETE FROM subjects WHERE id = ? AND student_id = ?",
            (subject_id, student_id),
        )
        return cursor.rowcount > 0
