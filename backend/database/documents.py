import json
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[1] / "memory.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_document_tables():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                session_id TEXT,
                filename TEXT NOT NULL,
                file_type TEXT NOT NULL,
                file_path TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'uploaded',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (user_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (session_id)
                    REFERENCES sessions(id)
                    ON DELETE SET NULL
            )
        """)

        columns = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(documents)"
            ).fetchall()
        }

        if "session_id" not in columns:
            conn.execute("""
                ALTER TABLE documents
                ADD COLUMN session_id TEXT
                REFERENCES sessions(id)
                ON DELETE SET NULL
            """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS document_chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_id INTEGER NOT NULL,
                chunk_index INTEGER NOT NULL,
                content TEXT NOT NULL,
                page_number INTEGER,
                metadata TEXT,

                FOREIGN KEY (document_id)
                    REFERENCES documents(id)
                    ON DELETE CASCADE,

                UNIQUE (document_id, chunk_index)
            )
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_documents_user
            ON documents(user_id)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_documents_session
            ON documents(session_id)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_document_chunks_document
            ON document_chunks(document_id, chunk_index)
        """)


def init_documents():
    init_document_tables()


def create_document(
    user_id,
    filename,
    file_type,
    file_path,
    session_id=None
):
    with get_connection() as conn:
        if session_id is not None:
            session = conn.execute(
                """
                SELECT id
                FROM sessions
                WHERE id = ? AND user_id = ?
                """,
                (session_id, user_id)
            ).fetchone()

            if session is None:
                raise PermissionError(
                    "Session does not belong to user"
                )

        cursor = conn.execute(
            """
            INSERT INTO documents (
                user_id,
                session_id,
                filename,
                file_type,
                file_path
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                user_id,
                session_id,
                filename,
                file_type,
                str(file_path)
            )
        )

        return cursor.lastrowid


def get_user_documents(user_id):
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                id,
                user_id,
                session_id,
                filename,
                file_type,
                status,
                created_at,
                updated_at
            FROM documents
            WHERE user_id = ?
            ORDER BY created_at DESC, id DESC
            """,
            (user_id,)
        ).fetchall()

        return [dict(row) for row in rows]


def get_session_documents(session_id, user_id):
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                id,
                user_id,
                session_id,
                filename,
                file_type,
                status,
                created_at,
                updated_at
            FROM documents
            WHERE session_id = ? AND user_id = ?
            ORDER BY created_at DESC, id DESC
            """,
            (session_id, user_id)
        ).fetchall()

        return [dict(row) for row in rows]


def get_document_by_id(document_id, user_id):
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT
                id,
                user_id,
                session_id,
                filename,
                file_type,
                file_path,
                status,
                created_at,
                updated_at
            FROM documents
            WHERE id = ? AND user_id = ?
            """,
            (document_id, user_id)
        ).fetchone()

        return dict(row) if row else None


def update_document_status(document_id, user_id, status):
    allowed_statuses = {
        "uploaded",
        "processing",
        "processed",
        "failed"
    }

    if status not in allowed_statuses:
        raise ValueError("Invalid document status")

    with get_connection() as conn:
        cursor = conn.execute(
            """
            UPDATE documents
            SET status = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ? AND user_id = ?
            """,
            (status, document_id, user_id)
        )

        return cursor.rowcount > 0


def save_document_chunks(document_id, user_id, chunks):
    with get_connection() as conn:
        document = conn.execute(
            """
            SELECT id
            FROM documents
            WHERE id = ? AND user_id = ?
            """,
            (document_id, user_id)
        ).fetchone()

        if document is None:
            raise PermissionError(
                "Document does not belong to user"
            )

        conn.execute(
            """
            DELETE FROM document_chunks
            WHERE document_id = ?
            """,
            (document_id,)
        )

        rows = []

        for index, chunk in enumerate(chunks):
            content = str(chunk.get("content", "")).strip()

            if not content:
                continue

            metadata = chunk.get("metadata")

            if metadata is not None and not isinstance(metadata, str):
                metadata = json.dumps(
                    metadata,
                    ensure_ascii=False
                )

            rows.append((
                document_id,
                int(chunk.get("chunk_index", index)),
                content,
                chunk.get("page_number"),
                metadata
            ))

        if rows:
            conn.executemany(
                """
                INSERT INTO document_chunks (
                    document_id,
                    chunk_index,
                    content,
                    page_number,
                    metadata
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                rows
            )

        conn.execute(
            """
            UPDATE documents
            SET status = 'processed',
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ? AND user_id = ?
            """,
            (document_id, user_id)
        )

        return len(rows)


def get_document_chunks(document_id, user_id):
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                c.id,
                c.document_id,
                c.chunk_index,
                c.content,
                c.page_number,
                c.metadata
            FROM document_chunks c
            JOIN documents d
                ON d.id = c.document_id
            WHERE d.id = ? AND d.user_id = ?
            ORDER BY c.chunk_index ASC
            """,
            (document_id, user_id)
        ).fetchall()

        return [dict(row) for row in rows]



def get_session_document_chunks(session_id, user_id):
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                d.id AS document_id,
                d.filename,
                c.chunk_index,
                c.content,
                c.page_number,
                c.metadata
            FROM documents d
            JOIN document_chunks c
                ON c.document_id = d.id
            WHERE d.session_id = ?
              AND d.user_id = ?
              AND d.status = 'processed'
            ORDER BY d.id ASC, c.chunk_index ASC
            """,
            (session_id, user_id)
        ).fetchall()

        results = []

        for row in rows:
            item = dict(row)
            raw_metadata = item.get("metadata")

            if isinstance(raw_metadata, str):
                try:
                    item["metadata"] = json.loads(raw_metadata)
                except (json.JSONDecodeError, TypeError):
                    item["metadata"] = {}

            elif not isinstance(raw_metadata, dict):
                item["metadata"] = {}

            results.append(item)

        return results


def delete_document(document_id, user_id):
    with get_connection() as conn:
        cursor = conn.execute(
            """
            DELETE FROM documents
            WHERE id = ? AND user_id = ?
            """,
            (document_id, user_id)
        )

        return cursor.rowcount > 0

    
def delete_session_documents(session_id, user_id):
    """
    Delete documents linked to a session.
    Document chunks are deleted automatically through CASCADE.
    Return file paths so the API can remove the physical files.
    """
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT file_path
            FROM documents
            WHERE session_id = ? AND user_id = ?
            """,
            (session_id, user_id)
        ).fetchall()

        conn.execute(
            """
            DELETE FROM documents
            WHERE session_id = ? AND user_id = ?
            """,
            (session_id, user_id)
        )

        return [row["file_path"] for row in rows]
