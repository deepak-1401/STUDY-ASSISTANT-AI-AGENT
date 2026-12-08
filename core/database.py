from contextlib import contextmanager
from pathlib import Path
import mysql.connector
from core.config import db_config

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "database" / "schema.sql"


def _connect(include_db: bool = True):
    kwargs = {
        "host": db_config.host,
        "port": db_config.port,
        "user": db_config.user,
        "password": db_config.password,
    }
    if include_db:
        kwargs["database"] = db_config.database
    return mysql.connector.connect(**kwargs)


@contextmanager
def get_db_transaction(dictionary: bool = False):
    """Provides a cursor inside an atomic transaction (auto-commits or rolls back)."""
    conn = _connect(include_db=True)
    cursor = conn.cursor(dictionary=dictionary)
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
        conn = _connect(include_db=True)
        conn.close()
        return True, "MySQL Connected"
    except Exception as e:
        return False, f"MySQL Error: {e}"


def init_db() -> None:
    """Executes database/schema.sql and ensures a default student profile exists."""
    sql_script = SCHEMA_PATH.read_text(encoding="utf-8")
    conn = _connect(include_db=False)
    cursor = conn.cursor()
    try:
        for statement in sql_script.split(";"):
            stmt = statement.strip()
            if stmt:
                cursor.execute(stmt)
        conn.commit()
    finally:
        cursor.close()
        conn.close()

    # Ensure default student profile (id=1) exists for desktop single-user mode
    with get_db_transaction() as (_, cursor):
        cursor.execute("SELECT COUNT(*) FROM student_profile")
        if cursor.fetchone()[0] == 0:
            cursor.execute(
                "INSERT INTO student_profile (name, learning_level) VALUES (%s, %s)",
                ("Student", "Beginner"),
            )


# ==========================================
# Backward-Compatible Helpers for main.py & services/
# ==========================================
def save_topic(topic: str, roadmap: str) -> int:
    with get_db_transaction() as (_, cursor):
        cursor.execute(
            "INSERT INTO topics (topic, roadmap) VALUES (%s, %s)",
            (topic, roadmap),
        )
        return cursor.lastrowid


def save_session(concept: str, explanation: str) -> int:
    with get_db_transaction() as (_, cursor):
        cursor.execute(
            "INSERT INTO sessions (concept, explanation) VALUES (%s, %s)",
            (concept, explanation),
        )
        return cursor.lastrowid


def save_quiz_result(topic: str, score: int, total: int) -> int:
    percentage = round((score / total) * 100, 1) if total > 0 else 0.0
    with get_db_transaction() as (_, cursor):
        cursor.execute(
            "INSERT INTO quiz_results (topic, score, total, percentage) VALUES (%s, %s, %s, %s)",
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


if __name__ == "__main__":
    init_db()
    print(f"Schema '{db_config.database}' upgraded and verified successfully!")