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
"""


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


def init_db() -> None:
    """Creates all SQLite tables and ensures a default student profile exists."""
    conn = _connect()
    try:
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.executescript(_SCHEMA_SQL)
        conn.commit()
    finally:
        conn.close()

    # Ensure default student profile (id=1) exists for desktop single-user mode
    with get_db_transaction() as (_, cursor):
        cursor.execute("SELECT COUNT(*) FROM student_profile")
        if cursor.fetchone()[0] == 0:
            cursor.execute(
                "INSERT INTO student_profile (name, learning_level) VALUES (?, ?)",
                ("Student", "Beginner"),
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


def get_weak_topics(student_id: int = 1, threshold: float = 60.0) -> list[dict]:
    with get_db_transaction(dictionary=True) as (_, cursor):
        cursor.execute(
            """
            SELECT topic_name AS topic,
                   ROUND(mastery_score, 1) AS avg_score,
                   attempts_count AS attempts,
                   status
            FROM topic_mastery
            WHERE student_id = ? AND mastery_score < ?
            ORDER BY mastery_score ASC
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
