import os
from pathlib import Path
import mysql.connector
from dotenv import load_dotenv

# Load credentials from .env file in the project root
ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(ENV_PATH)

DB_HOST = os.getenv("MYSQL_HOST", "localhost")
DB_PORT = int(os.getenv("MYSQL_PORT", "3306"))
DB_USER = os.getenv("MYSQL_USER", "root")
DB_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
DB_NAME = os.getenv("MYSQL_DATABASE", "study_assistant")

def _get_connection(use_database: bool = True):
    """Creates and returns a MySQL connection."""
    config = {
        "host": DB_HOST,
        "port": DB_PORT,
        "user": DB_USER,
        "password": DB_PASSWORD,
    }
    if use_database:
        config["database"] = DB_NAME
    return mysql.connector.connect(**config)

def _get_connection(use_database: bool = True):
    """Creates and returns a MySQL connection."""
    config = {
        "host": DB_HOST,
        "port": DB_PORT,
        "user": DB_USER,
        "password": DB_PASSWORD,
    }
    if use_database:
        config["database"] = DB_NAME
    return mysql.connector.connect(**config)


def init_db() -> None:
    """Creates the MySQL database and tables if they do not exist yet."""
    # 1. Connect without a database first to ensure the database exists
    conn = _get_connection(use_database=False)
    try:
        cursor = conn.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}`")
        conn.commit()
    finally:
        cursor.close()
        conn.close()

    # 2. Connect to the database and create the 3 tables
    conn = _get_connection(use_database=True)
    try:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS topics (
                id INT AUTO_INCREMENT PRIMARY KEY,
                topic VARCHAR(255) NOT NULL,
                roadmap LONGTEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id INT AUTO_INCREMENT PRIMARY KEY,
                concept VARCHAR(255) NOT NULL,
                explanation LONGTEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS quiz_results (
                id INT AUTO_INCREMENT PRIMARY KEY,
                topic VARCHAR(255) NOT NULL,
                score INT NOT NULL,
                total INT NOT NULL,
                percentage FLOAT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
    finally:
        cursor.close()
        conn.close()


def save_topic(topic: str, roadmap: str) -> int:
    """Saves a Learn Mode roadmap and returns its new row ID."""
    conn = _get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO topics (topic, roadmap) VALUES (%s, %s)",
            (topic, roadmap),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        cursor.close()
        conn.close()


def save_session(concept: str, explanation: str) -> int:
    """Saves a Teacher Mode explanation and returns its new row ID."""
    conn = _get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO sessions (concept, explanation) VALUES (%s, %s)",
            (concept, explanation),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        cursor.close()
        conn.close()


def save_quiz_result(topic: str, score: int, total: int) -> int:
    """Logs a Test Mode score and percentage, returning its new row ID."""
    percentage = round((score / total) * 100, 1) if total > 0 else 0.0
    conn = _get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO quiz_results (topic, score, total, percentage) VALUES (%s, %s, %s, %s)",
            (topic, score, total, percentage),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        cursor.close()
        conn.close()


def get_all_topics() -> list[dict]:
    """Returns all saved Learn Mode roadmaps, newest first."""
    conn = _get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, topic, roadmap, created_at FROM topics ORDER BY id DESC"
        )
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def get_all_sessions() -> list[dict]:
    """Returns all saved Teacher Mode notes, newest first."""
    conn = _get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, concept, explanation, created_at FROM sessions ORDER BY id DESC"
        )
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def get_quiz_results() -> list[dict]:
    """Returns all logged Test Mode results, newest first."""
    conn = _get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, topic, score, total, percentage, created_at FROM quiz_results ORDER BY id DESC"
        )
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    init_db()
    print(f"MySQL database '{DB_NAME}' and tables initialised successfully!")