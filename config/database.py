"""
SQLite connection and session lifecycle. SRS §5.1, §8.1.
"""
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_PATH = os.getenv("DATABASE_URL", "data/agent.db")


def get_db_path() -> str:
    path = Path(DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    return str(path)


@contextmanager
def get_connection():
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    """Create Session and AuditEntry tables if they do not exist."""
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS session (
                session_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                created_at TEXT NOT NULL,
                last_active TEXT NOT NULL,
                status TEXT NOT NULL CHECK (status IN ('active', 'expired', 'closed'))
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS audit_entry (
                entry_id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                hook_id TEXT NOT NULL,
                node_id TEXT,
                action TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                diff TEXT,
                status TEXT NOT NULL CHECK (status IN ('success', 'failed', 'cancelled')),
                FOREIGN KEY (session_id) REFERENCES session(session_id)
            )
        """)
