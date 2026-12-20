
import sqlite3
import uuid
from pathlib import Path
from datetime import datetime, timezone
from contextlib import contextmanager

# Database location
BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "chat_history.db"


@contextmanager
def get_connection():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():

    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                filename TEXT NOT NULL,
                document_text TEXT NOT NULL,
                created_at TEXT NOT NULL,
                title_source TEXT NOT NULL DEFAULT 'filename'
            )
        """)

        session_columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(sessions)").fetchall()
        }
        if "title_source" not in session_columns:
            conn.execute(
                "ALTER TABLE sessions "
                "ADD COLUMN title_source TEXT NOT NULL DEFAULT 'filename'"
            )

        conn.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                filename TEXT NOT NULL,
                document_text TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_primary INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY(session_id)
                REFERENCES sessions(id)
                ON DELETE CASCADE
            )
        """)

        document_columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(documents)").fetchall()
        }
        if "is_primary" not in document_columns:
            conn.execute(
                "ALTER TABLE documents "
                "ADD COLUMN is_primary INTEGER NOT NULL DEFAULT 0"
            )

        conn.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS idx_primary_document_per_session
            ON documents(session_id)
            WHERE is_primary = 1
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (session_id)
                REFERENCES sessions(id)
                ON DELETE CASCADE
            )
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_messages_session
            ON messages(session_id)
        """)

        conn.commit()


def create_session(
    filename,
    document_text,
    title=None,
    title_source="filename"
):

    session_id = str(uuid.uuid4())
    document_id = str(uuid.uuid4())

    title = title or filename.rsplit(".", 1)[0]

    created_at = datetime.now(timezone.utc).isoformat()

    with get_connection() as conn:

        conn.execute("""
            INSERT INTO sessions
            (id, title, filename, document_text, created_at, title_source)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            session_id,
            title,
            filename,
            document_text,
            created_at,
            title_source
        ))

        conn.execute("""
            INSERT INTO documents
            (id, session_id, filename, document_text, is_primary)
            VALUES (?, ?, ?, ?, 1)
        """, (
            document_id,
            session_id,
            filename,
            document_text
        ))

    return {
        "id": session_id,
        "document_id": document_id,
        "title": title,
        "filename": filename,
        "created_at": created_at
    }


def save_messages(session_id, question, answer):

    created_at = datetime.now(timezone.utc).isoformat()

    with get_connection() as conn:

        conn.execute("""
            INSERT INTO messages
            (session_id, role, content, created_at)
            VALUES (?, ?, ?, ?)
        """, (
            session_id,
            "user",
            question,
            created_at
        ))

        conn.execute("""
            INSERT INTO messages
            (session_id, role, content, created_at)
            VALUES (?, ?, ?, ?)
        """, (
            session_id,
            "assistant",
            answer,
            created_at
        ))


def get_all_sessions():

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT id, title, filename, created_at
            FROM sessions
            ORDER BY created_at DESC
        """).fetchall()

    return [dict(row) for row in rows]


def get_session(session_id):

    with get_connection() as conn:

        row = conn.execute("""
            SELECT *
            FROM sessions
            WHERE id = ?
        """, (session_id,)).fetchone()

    return dict(row) if row else None


def update_session_title(session_id, title, title_source):
    with get_connection() as conn:
        cursor = conn.execute(
            """
            UPDATE sessions
            SET title = ?, title_source = ?
            WHERE id = ?
            """,
            (title, title_source, session_id)
        )

    return cursor.rowcount > 0


def get_session_messages(session_id):

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT id, role, content, created_at
            FROM messages
            WHERE session_id = ?
            ORDER BY id ASC
        """, (session_id,)).fetchall()

    return [dict(row) for row in rows]


def delete_session(session_id):

    with get_connection() as conn:

        cursor = conn.execute("""
            DELETE FROM sessions
            WHERE id = ?
        """, (session_id,))

        conn.execute("""
            DELETE FROM messages
            WHERE session_id = ?
        """, (session_id,))

        return cursor.rowcount > 0


def create_document(session_id, filename, document_text):
    document_id = str(uuid.uuid4())

    with get_connection() as conn:
        primary_exists = conn.execute(
            """
            SELECT 1 FROM documents
            WHERE session_id = ? AND is_primary = 1
            """,
            (session_id,)
        ).fetchone()
        is_primary = primary_exists is None

        conn.execute(
            """
            INSERT INTO documents
            (id, session_id, filename, document_text, is_primary)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                document_id,
                session_id,
                filename,
                document_text,
                int(is_primary)
            )
        )

        if is_primary:
            conn.execute(
                """
                UPDATE sessions
                SET title = CASE
                        WHEN title_source = 'conversation' THEN title
                        ELSE ?
                    END,
                    filename = ?,
                    document_text = ?,
                    title_source = CASE
                        WHEN title_source = 'conversation' THEN title_source
                        ELSE 'filename'
                    END
                WHERE id = ?
                """,
                (filename.rsplit(".", 1)[0], filename, document_text, session_id)
            )

    return {
        "id": document_id,
        "session_id": session_id,
        "filename": filename,
        "is_primary": is_primary
    }


def get_document(session_id, document_id):
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT id, session_id, filename, document_text, created_at, is_primary
            FROM documents
            WHERE session_id = ? AND id = ?
            """,
            (session_id, document_id)
        ).fetchone()

    return dict(row) if row else None


def ensure_primary_document(session_id, document_id=None):
    with get_connection() as conn:
        primary = conn.execute(
            """
            SELECT id, session_id, filename, created_at, is_primary
            FROM documents
            WHERE session_id = ? AND is_primary = 1
            """,
            (session_id,)
        ).fetchone()
        if primary:
            return dict(primary)

        session = conn.execute(
            "SELECT filename, document_text FROM sessions WHERE id = ?",
            (session_id,)
        ).fetchone()
        if not session:
            return None

        if session["filename"] == "No PDFs uploaded" and not session["document_text"]:
            return None

        primary_id = document_id or str(uuid.uuid4())
        conn.execute(
            """
            INSERT OR IGNORE INTO documents
            (id, session_id, filename, document_text, is_primary)
            VALUES (?, ?, ?, ?, 1)
            """,
            (
                primary_id,
                session_id,
                session["filename"],
                session["document_text"]
            )
        )

        return {
            "id": primary_id,
            "session_id": session_id,
            "filename": session["filename"],
            "is_primary": True
        }


def delete_document(session_id, document_id):
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT id, session_id, filename, document_text, is_primary
            FROM documents
            WHERE session_id = ? AND id = ?
            """,
            (session_id, document_id)
        ).fetchone()
        if not row:
            return None

        deleted_document = dict(row)
        conn.execute(
            "DELETE FROM documents WHERE session_id = ? AND id = ?",
            (session_id, document_id)
        )

        if row["is_primary"]:
            replacement = conn.execute(
                """
                SELECT id, filename, document_text
                FROM documents
                WHERE session_id = ?
                ORDER BY created_at ASC, id ASC
                LIMIT 1
                """,
                (session_id,)
            ).fetchone()

            if replacement:
                conn.execute(
                    "UPDATE documents SET is_primary = 1 WHERE id = ?",
                    (replacement["id"],)
                )
                conn.execute(
                    """
                    UPDATE sessions
                    SET title = CASE
                            WHEN title_source = 'conversation' THEN title
                            ELSE ?
                        END,
                        filename = ?,
                        document_text = ?,
                        title_source = CASE
                            WHEN title_source = 'conversation' THEN title_source
                            ELSE 'filename'
                        END
                    WHERE id = ?
                    """,
                    (
                        replacement["filename"].rsplit(".", 1)[0],
                        replacement["filename"],
                        replacement["document_text"],
                        session_id
                    )
                )
            else:
                conn.execute(
                    """
                    UPDATE sessions
                    SET title = CASE
                            WHEN title_source = 'conversation' THEN title
                            ELSE 'Empty chat'
                        END,
                        filename = 'No PDFs uploaded',
                        document_text = '',
                        title_source = CASE
                            WHEN title_source = 'conversation' THEN title_source
                            ELSE 'filename'
                        END
                    WHERE id = ?
                    """,
                    (session_id,)
                )

        return deleted_document


def get_session_documents(session_id):
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, filename, created_at, is_primary
            FROM documents
            WHERE session_id = ?
            ORDER BY is_primary DESC, created_at ASC
            """,
            (session_id,)
        ).fetchall()

        return [dict(row) for row in rows]