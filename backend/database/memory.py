
import sqlite3
import uuid
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[1] / "memory.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_memory_tables():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                title TEXT,
                user_id INTEGER REFERENCES users(id),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                message TEXT NOT NULL,
                FOREIGN KEY (session_id) REFERENCES sessions(id)
            )
        """)

        columns = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(sessions)"
            ).fetchall()
        }

        if "user_id" not in columns:
            conn.execute(
                "ALTER TABLE sessions ADD COLUMN user_id INTEGER"
            )

        if "created_at" not in columns:
            conn.execute(
                "ALTER TABLE sessions ADD COLUMN created_at TEXT"
            )
            conn.execute("""
                UPDATE sessions
                SET created_at = CURRENT_TIMESTAMP
                WHERE created_at IS NULL OR TRIM(created_at) = ''
            """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_sessions_user
            ON sessions(user_id)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_messages_session
            ON messages(session_id, id)
        """)


def create_session(user_id, title="New Chat"):
    session_id = str(uuid.uuid4())

    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO sessions (id, title, user_id)
            VALUES (?, ?, ?)
            """,
            (session_id, title, user_id)
        )

    return session_id


def update_session_title(session_id, user_id, message):
    # تحويل أول رسالة إلى عنوان مختصر
    title = " ".join(message.split())

    max_length = 45

    if len(title) > max_length:
        shortened = title[:max_length].rsplit(" ", 1)[0]
        title = (shortened or title[:max_length]).rstrip() + "…"

    with get_connection() as conn:
        conn.execute(
            """
            UPDATE sessions
            SET title = ?
            WHERE id = ?
              AND user_id = ?
              AND (title IS NULL OR TRIM(title) = '' OR title = 'New Chat')
            """,
            (title, session_id, user_id)
        )


def session_belongs_to_user(session_id, user_id):
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT id FROM sessions
            WHERE id = ? AND user_id = ?
            """,
            (session_id, user_id)
        ).fetchone()

    return row is not None


def save(session_id, user_id, role, message):
    with get_connection() as conn:
        result = conn.execute(
            """
            SELECT id FROM sessions
            WHERE id = ? AND user_id = ?
            """,
            (session_id, user_id)
        ).fetchone()

        if result is None:
            raise PermissionError("Session does not belong to user")

        conn.execute(
            """
            INSERT INTO messages (session_id, role, message)
            VALUES (?, ?, ?)
            """,
            (session_id, role, message)
        )

        conn.execute(
            """
            UPDATE sessions
            SET created_at = CURRENT_TIMESTAMP
            WHERE id = ? AND user_id = ?
            """,
            (session_id, user_id)
        )


def load_last(session_id, user_id, limit=10):
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT m.role, m.message
            FROM messages m
            JOIN sessions s ON s.id = m.session_id
            WHERE s.id = ? AND s.user_id = ?
            ORDER BY m.id DESC
            LIMIT ?
            """,
            (session_id, user_id, limit)
        ).fetchall()

    return [
        {
            "role": row["role"],
            "content": row["message"]
        }
        for row in reversed(rows)
    ]


def get_sessions(user_id):
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, title, created_at
            FROM sessions
            WHERE user_id = ?
            ORDER BY created_at DESC
            """,
            (user_id,)
        ).fetchall()

    return [dict(row) for row in rows]


def get_session_messages(session_id, user_id):
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT m.role, m.message
            FROM messages m
            JOIN sessions s ON s.id = m.session_id
            WHERE s.id = ? AND s.user_id = ?
            ORDER BY m.id ASC
            """,
            (session_id, user_id)
        ).fetchall()

    return [
        {
            "role": row["role"],
            "content": row["message"]
        }
        for row in rows
    ]


init_memory_tables()


def rename_session(session_id: int, user_id: int, new_title: str):
    title = " ".join(new_title.split()).strip()

    if not title:
        raise ValueError("Conversation title cannot be empty")

    title = title[:60]

    with get_connection() as conn:
        result = conn.execute(
            """
            UPDATE sessions
            SET title = ?
            WHERE id = ? AND user_id = ?
            """,
            (title, session_id, user_id)
        )

        return result.rowcount > 0

    
def delete_session(session_id: str, user_id: int):
    """
    Delete a session and all its messages.
    Only the owner of the session can delete it.
    """
    with get_connection() as conn:
        session = conn.execute(
            """
            SELECT id
            FROM sessions
            WHERE id = ? AND user_id = ?
            """,
            (session_id, user_id)
        ).fetchone()

        if session is None:
            return False

        # Delete messages first because there is no ON DELETE CASCADE.
        conn.execute(
            """
            DELETE FROM messages
            WHERE session_id = ?
            """,
            (session_id,)
        )

        conn.execute(
            """
            DELETE FROM sessions
            WHERE id = ? AND user_id = ?
            """,
            (session_id, user_id)
        )

        return True
