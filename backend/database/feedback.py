
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[1] / "memory.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    return conn


def init_feedback_table():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question TEXT,
                answer TEXT,
                rating INTEGER,
                comment TEXT
            )
        """)
        conn.commit()


def save_feedback(question, answer, rating, comment=""):
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO feedback (question, answer, rating, comment)
            VALUES (?, ?, ?, ?)
            """,
            (question, answer, rating, comment)
        )
        conn.commit()
        return cursor.lastrowid
