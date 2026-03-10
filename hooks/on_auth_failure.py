"""
HK-06 — on-auth-failure hook.
Runs whenever auth dependency rejects a request.
"""
from __future__ import annotations

from db.session_repo import create_audit_entry


async def on_auth_failure(session_id: str | None, reason: str) -> str | None:
    if not session_id:
        return None
    entry = create_audit_entry(
        session_id=session_id,
        hook_id="on-auth-failure",
        node_id=None,
        action="auth_failure",
        status="failed",
        diff=reason[:2000],
    )
    return entry["entry_id"]

