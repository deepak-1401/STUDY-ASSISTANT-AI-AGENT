from contextlib import contextmanager
from pathlib import Path
import sqlite3
from core.config import db_config

_ALLOWED_TABLES = frozenset({
    "topics",
    "sessions",
    "quiz_results",
    "quiz_questions",
    "topic_mastery",
    "student_profile",
    "subjects",
    "study_plans",
    "study_tasks",
    "documents",
    "agent_runs",
})

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS topics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    topic TEXT NOT NULL,
    roadmap TEXT NOT NULL,
    created_at TEXT DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    concept TEXT NOT NULL,
    explanation TEXT NOT NULL,
    created_at TEXT DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS quiz_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    topic TEXT NOT NULL,
    score INTEGER NOT NULL,
    total INTEGER NOT NULL,
    percentage REAL NOT NULL,
    created_at TEXT DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS student_profile (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL DEFAULT 'Student',
    learning_level TEXT NOT NULL DEFAULT 'Beginner'
        CHECK (learning_level IN ('Beginner', 'Intermediate', 'Exam Prep')),
    learning_goals TEXT,
    preferred_style TEXT DEFAULT 'Step-by-step with examples',
    daily_study_hours REAL DEFAULT 1.0,
    preferred_difficulty TEXT DEFAULT 'Medium'
        CHECK (preferred_difficulty IN ('Easy', 'Medium', 'Hard')),
    created_at TEXT DEFAULT (datetime('now', 'localtime')),
    updated_at TEXT DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS subjects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    exam_date TEXT NULL,
    created_at TEXT DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (student_id) REFERENCES student_profile(id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS topic_mastery (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    subject_id INTEGER NULL,
    topic_name TEXT NOT NULL,
    attempts_count INTEGER NOT NULL DEFAULT 0,
    correct_answers INTEGER NOT NULL DEFAULT 0,
    total_questions INTEGER NOT NULL DEFAULT 0,
    mastery_score REAL NOT NULL DEFAULT 0.0,
    status TEXT NOT NULL DEFAULT 'Weak'
        CHECK (status IN ('Weak', 'Improving', 'Good', 'Strong')),
    last_practiced TEXT DEFAULT (datetime('now', 'localtime')),
    UNIQUE (student_id, topic_name),
    FOREIGN KEY (student_id) REFERENCES student_profile(id)
        ON DELETE CASCADE,
    FOREIGN KEY (subject_id) REFERENCES subjects(id)
        ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS quiz_questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    quiz_result_id INTEGER NOT NULL,
    topic TEXT NOT NULL,
    difficulty TEXT NOT NULL DEFAULT 'Medium'
        CHECK (difficulty IN ('Easy', 'Medium', 'Hard')),
    question_text TEXT NOT NULL,
    option_a TEXT NOT NULL,
    option_b TEXT NOT NULL,
    option_c TEXT NOT NULL,
    option_d TEXT NOT NULL,
    correct_answer TEXT NOT NULL,
    user_answer TEXT NULL,
    is_correct INTEGER NOT NULL DEFAULT 0,
    explanation TEXT,
    created_at TEXT DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (quiz_result_id) REFERENCES quiz_results(id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS study_plans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    subject_id INTEGER NULL,
    title TEXT NOT NULL,
    duration_days INTEGER NOT NULL DEFAULT 7,
    status TEXT NOT NULL DEFAULT 'Active'
        CHECK (status IN ('Active', 'Completed', 'Archived')),
    created_at TEXT DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (student_id) REFERENCES student_profile(id)
        ON DELETE CASCADE,
    FOREIGN KEY (subject_id) REFERENCES subjects(id)
        ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS study_tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    plan_id INTEGER NOT NULL,
    topic_name TEXT NOT NULL,
    scheduled_date TEXT NOT NULL,
    estimated_minutes INTEGER NOT NULL DEFAULT 60,
    task_type TEXT NOT NULL DEFAULT 'Learn'
        CHECK (task_type IN ('Learn', 'Practice', 'Quiz', 'Revision')),
    is_completed INTEGER NOT NULL DEFAULT 0,
    completed_at TEXT NULL,
    FOREIGN KEY (plan_id) REFERENCES study_plans(id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    subject_id INTEGER NULL,
    file_name TEXT NOT NULL,
    file_path TEXT NOT NULL,
    page_count INTEGER NOT NULL DEFAULT 0,
    chunk_count INTEGER NOT NULL DEFAULT 0,
    collection_name TEXT NOT NULL,
    uploaded_at TEXT DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (student_id) REFERENCES student_profile(id)
        ON DELETE CASCADE,
    FOREIGN KEY (subject_id) REFERENCES subjects(id)
        ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS agent_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    user_request TEXT NOT NULL,
    selected_action TEXT,
    tool_name TEXT,
    tool_input TEXT,
    tool_output_summary TEXT,
    status TEXT NOT NULL DEFAULT 'Success'
        CHECK (status IN ('Success', 'Failed', 'Stopped')),
    created_at TEXT DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (student_id) REFERENCES student_profile(id)
        ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_subjects_student ON subjects(student_id);
CREATE INDEX IF NOT EXISTS idx_topic_mastery_student_subject ON topic_mastery(student_id, subject_id);
CREATE INDEX IF NOT EXISTS idx_quiz_questions_topic ON quiz_questions(topic);
CREATE INDEX IF NOT EXISTS idx_quiz_questions_result ON quiz_questions(quiz_result_id);
"""

_VALID_DIFFICULTIES = frozenset({"Easy", "Medium", "Hard"})
_VALID_MASTERY_STATUSES = frozenset({"Weak", "Improving", "Good", "Strong"})

# Safe, additive migrations for older v1.0 SQLite databases
_COLUMN_MIGRATIONS = (
    ("student_profile", "preferred_style", "TEXT DEFAULT 'Step-by-step with examples'"),
    ("student_profile", "daily_study_hours", "REAL DEFAULT 1.0"),
    ("student_profile", "preferred_difficulty", "TEXT DEFAULT 'Medium'"),
    ("student_profile", "learning_goals", "TEXT"),
    ("student_profile", "updated_at", "TEXT"),
    ("topic_mastery", "subject_id", "INTEGER NULL"),
    ("topic_mastery", "last_practiced", "TEXT"),
    ("quiz_questions", "difficulty", "TEXT NOT NULL DEFAULT 'Medium'"),
    ("quiz_questions", "explanation", "TEXT"),
    ("quiz_questions", "created_at", "TEXT"),
)


class _DictCursor(sqlite3.Cursor):
    """Cursor subclass returning plain Python dicts when dictionary=True."""

    def fetchone(self):
        row = super().fetchone()
        return dict(row) if row is not None else None

    def fetchall(self):
        return [dict(row) for row in super().fetchall()]

    def fetchmany(self, size=None):
        rows = super().fetchmany() if size is None else super().fetchmany(size)
        return [dict(row) for row in rows]

    def __iter__(self):
        return (dict(row) for row in super().__iter__())


def _connect() -> sqlite3.Connection:
    db_path = Path(db_config.sqlite_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def get_db_transaction(dictionary: bool = False):
    """Provides a cursor inside an atomic transaction (auto-commits or rolls back)."""
    conn = _connect()
    cursor = conn.cursor(_DictCursor) if dictionary else conn.cursor()
    try:
        yield conn, cursor
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def check_db_connection() -> tuple[bool, str]:
    """Quick health check used by the desktop UI status indicator."""
    try:
        conn = _connect()
        try:
            conn.execute("SELECT 1")
        finally:
            conn.close()
        return True, "SQLite Ready"
    except Exception as e:
        return False, f"SQLite Error: {e}"


def _ensure_column(conn: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    """Adds a missing column to an existing table without losing data."""
    if table not in _ALLOWED_TABLES:
        raise ValueError(f"Unsupported table name: {table}")
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    existing_cols = {row[1] for row in rows}
    if column not in existing_cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def init_db() -> None:
    """Creates all SQLite tables, applies additive migrations, and seeds default profile."""
    conn = _connect()
    try:
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.executescript(_SCHEMA_SQL)
        for table, column, definition in _COLUMN_MIGRATIONS:
            _ensure_column(conn, table, column, definition)
        conn.commit()
    finally:
        conn.close()

    # Ensure default student profile (id=1) exists for desktop single-user mode
    with get_db_transaction() as (_, cursor):
        cursor.execute("SELECT COUNT(*) FROM student_profile")
        if cursor.fetchone()[0] == 0:
            cursor.execute(
                """
                INSERT INTO student_profile (
                    name, learning_level, preferred_style,
                    daily_study_hours, preferred_difficulty
                ) VALUES (?, ?, ?, ?, ?)
                """,
                ("Student", "Beginner", "Step-by-step with examples", 1.0, "Medium"),
            )


# ==========================================
# Backward-Compatible Helpers for main.py & services/
# ==========================================
def save_topic(topic: str, roadmap: str) -> int:
    with get_db_transaction() as (_, cursor):
        cursor.execute(
            "INSERT INTO topics (topic, roadmap) VALUES (?, ?)",
            (topic, roadmap),
        )
        return cursor.lastrowid


def save_session(concept: str, explanation: str) -> int:
    with get_db_transaction() as (_, cursor):
        cursor.execute(
            "INSERT INTO sessions (concept, explanation) VALUES (?, ?)",
            (concept, explanation),
        )
        return cursor.lastrowid


def save_quiz_result(topic: str, score: int, total: int) -> int:
    percentage = round((score / total) * 100, 1) if total > 0 else 0.0
    with get_db_transaction() as (_, cursor):
        cursor.execute(
            "INSERT INTO quiz_results (topic, score, total, percentage) VALUES (?, ?, ?, ?)",
            (topic, score, total, percentage),
        )
        return cursor.lastrowid


def get_all_topics() -> list[dict]:
    with get_db_transaction(dictionary=True) as (_, cursor):
        cursor.execute(
            "SELECT id, topic, roadmap, created_at FROM topics ORDER BY id DESC"
        )
        return cursor.fetchall()


def get_all_sessions() -> list[dict]:
    with get_db_transaction(dictionary=True) as (_, cursor):
        cursor.execute(
            "SELECT id, concept, explanation, created_at FROM sessions ORDER BY id DESC"
        )
        return cursor.fetchall()


def get_quiz_results() -> list[dict]:
    with get_db_transaction(dictionary=True) as (_, cursor):
        cursor.execute(
            "SELECT id, topic, score, total, percentage, created_at FROM quiz_results ORDER BY id DESC"
        )
        return cursor.fetchall()


def _insert_quiz_questions(
    cursor,
    quiz_result_id: int,
    topic: str,
    items: list[dict],
    default_difficulty: str = "Medium",
) -> list[int]:
    inserted_ids: list[int] = []
    fallback_diff = default_difficulty if default_difficulty in _VALID_DIFFICULTIES else "Medium"
    for item in items:
        raw_diff = (item.get("difficulty") or fallback_diff).strip().title()
        difficulty = raw_diff if raw_diff in _VALID_DIFFICULTIES else fallback_diff
        question_text = item.get("question_text") or item.get("question") or ""
        created_at = item.get("created_at")

        if created_at:
            cursor.execute(
                """
                INSERT INTO quiz_questions (
                    quiz_result_id, topic, difficulty, question_text,
                    option_a, option_b, option_c, option_d,
                    correct_answer, user_answer, is_correct, explanation, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    quiz_result_id,
                    topic,
                    difficulty,
                    question_text,
                    item["option_a"],
                    item["option_b"],
                    item["option_c"],
                    item["option_d"],
                    item["correct_answer"],
                    item.get("user_answer"),
                    int(bool(item.get("is_correct", False))),
                    item.get("explanation", ""),
                    created_at,
                ),
            )
        else:
            cursor.execute(
                """
                INSERT INTO quiz_questions (
                    quiz_result_id, topic, difficulty, question_text,
                    option_a, option_b, option_c, option_d,
                    correct_answer, user_answer, is_correct, explanation
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    quiz_result_id,
                    topic,
                    difficulty,
                    question_text,
                    item["option_a"],
                    item["option_b"],
                    item["option_c"],
                    item["option_d"],
                    item["correct_answer"],
                    item.get("user_answer"),
                    int(bool(item.get("is_correct", False))),
                    item.get("explanation", ""),
                ),
            )
        inserted_ids.append(cursor.lastrowid)
    return inserted_ids


def save_quiz_questions(
    quiz_result_id: int,
    topic: str,
    items: list[dict],
    default_difficulty: str = "Medium",
    cursor=None,
) -> list[int]:
    """Saves individual MCQ attempt rows inside an existing or new transaction."""
    if cursor is not None:
        return _insert_quiz_questions(cursor, quiz_result_id, topic, items, default_difficulty)
    with get_db_transaction() as (_, tx_cursor):
        return _insert_quiz_questions(tx_cursor, quiz_result_id, topic, items, default_difficulty)


def _row_to_dict(cursor, row) -> dict:
    if isinstance(row, dict):
        return row
    if hasattr(row, "keys"):
        return dict(row)
    col_names = [desc[0] for desc in cursor.description]
    return dict(zip(col_names, row))


def get_quiz_questions_by_topic(topic: str, cursor=None) -> list[dict]:
    """Returns all logged MCQ attempts for a topic, oldest to newest."""
    sql = """
        SELECT id, quiz_result_id, topic, difficulty, question_text,
               option_a, option_b, option_c, option_d,
               correct_answer, user_answer, is_correct, explanation, created_at
        FROM quiz_questions
        WHERE topic = ?
        ORDER BY created_at ASC, id ASC
    """
    if cursor is not None:
        cursor.execute(sql, (topic,))
        return [_row_to_dict(cursor, row) for row in cursor.fetchall()]
    with get_db_transaction(dictionary=True) as (_, tx_cursor):
        tx_cursor.execute(sql, (topic,))
        return tx_cursor.fetchall()


def get_quiz_questions_by_result(quiz_result_id: int, cursor=None) -> list[dict]:
    """Returns all MCQ attempts belonging to a single quiz_results row."""
    sql = """
        SELECT id, quiz_result_id, topic, difficulty, question_text,
               option_a, option_b, option_c, option_d,
               correct_answer, user_answer, is_correct, explanation, created_at
        FROM quiz_questions
        WHERE quiz_result_id = ?
        ORDER BY id ASC
    """
    if cursor is not None:
        cursor.execute(sql, (quiz_result_id,))
        return [_row_to_dict(cursor, row) for row in cursor.fetchall()]
    with get_db_transaction(dictionary=True) as (_, tx_cursor):
        tx_cursor.execute(sql, (quiz_result_id,))
        return tx_cursor.fetchall()


def _perform_upsert_topic_mastery(
    cursor,
    student_id: int,
    topic_name: str,
    attempts_count: int,
    correct_answers: int,
    total_questions: int,
    mastery_score: float,
    status: str,
    subject_id: int | None = None,
    last_practiced: str | None = None,
) -> int:
    safe_status = status if status in _VALID_MASTERY_STATUSES else "Weak"
    clamped_score = round(max(0.0, min(100.0, float(mastery_score))), 2)

    cursor.execute(
        """
        SELECT id, subject_id FROM topic_mastery
        WHERE student_id = ? AND topic_name = ?
        """,
        (student_id, topic_name),
    )
    existing = cursor.fetchone()

    if existing is not None:
        existing_dict = _row_to_dict(cursor, existing)
        row_id = existing_dict["id"]
        resolved_subject_id = subject_id if subject_id is not None else existing_dict["subject_id"]
        if last_practiced:
            cursor.execute(
                """
                UPDATE topic_mastery
                SET subject_id = ?,
                    attempts_count = ?,
                    correct_answers = ?,
                    total_questions = ?,
                    mastery_score = ?,
                    status = ?,
                    last_practiced = ?
                WHERE id = ?
                """,
                (
                    resolved_subject_id,
                    attempts_count,
                    correct_answers,
                    total_questions,
                    clamped_score,
                    safe_status,
                    last_practiced,
                    row_id,
                ),
            )
        else:
            cursor.execute(
                """
                UPDATE topic_mastery
                SET subject_id = ?,
                    attempts_count = ?,
                    correct_answers = ?,
                    total_questions = ?,
                    mastery_score = ?,
                    status = ?,
                    last_practiced = datetime('now', 'localtime')
                WHERE id = ?
                """,
                (
                    resolved_subject_id,
                    attempts_count,
                    correct_answers,
                    total_questions,
                    clamped_score,
                    safe_status,
                    row_id,
                ),
            )
        return row_id

    if last_practiced:
        cursor.execute(
            """
            INSERT INTO topic_mastery (
                student_id, subject_id, topic_name, attempts_count,
                correct_answers, total_questions, mastery_score, status, last_practiced
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                student_id,
                subject_id,
                topic_name,
                attempts_count,
                correct_answers,
                total_questions,
                clamped_score,
                safe_status,
                last_practiced,
            ),
        )
    else:
        cursor.execute(
            """
            INSERT INTO topic_mastery (
                student_id, subject_id, topic_name, attempts_count,
                correct_answers, total_questions, mastery_score, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                student_id,
                subject_id,
                topic_name,
                attempts_count,
                correct_answers,
                total_questions,
                clamped_score,
                safe_status,
            ),
        )
    return cursor.lastrowid


def upsert_topic_mastery(
    student_id: int,
    topic_name: str,
    attempts_count: int,
    correct_answers: int,
    total_questions: int,
    mastery_score: float,
    status: str,
    subject_id: int | None = None,
    last_practiced: str | None = None,
    cursor=None,
) -> int:
    """Atomically inserts or updates a student's topic_mastery row."""
    if cursor is not None:
        return _perform_upsert_topic_mastery(
            cursor,
            student_id,
            topic_name,
            attempts_count,
            correct_answers,
            total_questions,
            mastery_score,
            status,
            subject_id=subject_id,
            last_practiced=last_practiced,
        )
    with get_db_transaction() as (_, tx_cursor):
        return _perform_upsert_topic_mastery(
            tx_cursor,
            student_id,
            topic_name,
            attempts_count,
            correct_answers,
            total_questions,
            mastery_score,
            status,
            subject_id=subject_id,
            last_practiced=last_practiced,
        )


def get_weak_topics(student_id: int = 1, threshold: float = 50.0) -> list[dict]:
    with get_db_transaction(dictionary=True) as (_, cursor):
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


def delete_record(table: str, record_id: int) -> bool:
    if table not in _ALLOWED_TABLES:
        raise ValueError(f"Unsupported table name: {table}")
    with get_db_transaction() as (_, cursor):
        cursor.execute(f"DELETE FROM {table} WHERE id = ?", (record_id,))
        return cursor.rowcount > 0


if __name__ == "__main__":
    init_db()
    print(f"SQLite database initialized and verified at '{db_config.sqlite_path}'!")
