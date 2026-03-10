"""
Session and audit persistence. SRS §5.1 Session fields; §5.2 AuditEntry.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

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


def create_message(
    session_id: str,
    role: str,
    content: str,
    language: str = "auto",
    message_id: str | None = None,
    timestamp: str | None = None,
) -> dict:
    msg_id = message_id or str(uuid.uuid4())
    ts = timestamp or _now_iso()
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO message (message_id, session_id, role, content, language, timestamp)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (msg_id, session_id, role, content, language, ts),
        )
    return {
        "message_id": msg_id,
        "session_id": session_id,
        "role": role,
        "content": content,
        "language": language,
        "timestamp": ts,
    }


def get_messages(session_id: str, limit: int = 100) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT message_id, session_id, role, content, language, timestamp
            FROM message
            WHERE session_id = ?
            ORDER BY timestamp ASC
            LIMIT ?
            """,
            (session_id, limit),
        ).fetchall()
    return [dict(r) for r in rows]


def create_audit_entry(
    session_id: str,
    hook_id: str,
    action: str,
    status: str,
    node_id: str | None = None,
    diff: str | None = None,
    timestamp: str | None = None,
) -> dict:
    entry_id = str(uuid.uuid4())
    ts = timestamp or _now_iso()
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO audit_entry (entry_id, session_id, hook_id, node_id, action, timestamp, diff, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (entry_id, session_id, hook_id, node_id, action, ts, diff, status),
        )
    return {
        "entry_id": entry_id,
        "session_id": session_id,
        "hook_id": hook_id,
        "node_id": node_id,
        "action": action,
        "timestamp": ts,
        "diff": diff,
        "status": status,
    }


def get_audit_entry_ids_since(session_id: str, since_timestamp: str) -> list[str]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT entry_id
            FROM audit_entry
            WHERE session_id = ? AND timestamp >= ?
            ORDER BY timestamp ASC
            """,
            (session_id, since_timestamp),
        ).fetchall()
    return [str(r["entry_id"]) for r in rows]


def prune_old_audit_entries(days: int = 30) -> int:
    threshold = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    with get_connection() as conn:
        cur = conn.execute(
            "DELETE FROM audit_entry WHERE timestamp < ?",
            (threshold,),
        )
        return int(cur.rowcount)
