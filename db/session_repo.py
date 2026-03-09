"""
Session and audit persistence. SRS §5.1 Session fields; §5.2 AuditEntry.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from config.database import get_connection

SESSION_STATUS = ("active", "expired", "closed")
AUDIT_STATUS = ("success", "failed", "cancelled")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def create_session(user_id: str) -> dict:
    session_id = str(uuid.uuid4())
    now = _now_iso()
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO session (session_id, user_id, created_at, last_active, status)
            VALUES (?, ?, ?, ?, 'active')
            """,
            (session_id, user_id, now, now),
        )
    return {
        "session_id": session_id,
        "user_id": user_id,
        "created_at": now,
        "last_active": now,
        "status": "active",
    }


def get_session(session_id: str) -> dict | None:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT session_id, user_id, created_at, last_active, status FROM session WHERE session_id = ?",
            (session_id,),
        ).fetchone()
    if not row:
        return None
    return dict(row)


def touch_session(session_id: str) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE session SET last_active = ? WHERE session_id = ?",
            (_now_iso(), session_id),
        )


def close_session(session_id: str) -> bool:
    with get_connection() as conn:
        cur = conn.execute(
            "UPDATE session SET status = 'closed' WHERE session_id = ?",
            (session_id,),
        )
        return cur.rowcount > 0


def get_audit_entries(session_id: str) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT entry_id, session_id, hook_id, node_id, action, timestamp, diff, status
            FROM audit_entry WHERE session_id = ? ORDER BY timestamp
            """,
            (session_id,),
        ).fetchall()
    return [dict(r) for r in rows]
