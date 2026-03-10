"""
HK-04 — on-error hook.
Runs when a subagent tool execution fails.
"""
from __future__ import annotations

from db.session_repo import create_audit_entry
from typing import Any


async def on_error(ctx: Any, action: str, error_message: str) -> str:
    entry = create_audit_entry(
        session_id=ctx.session_id,
        hook_id="on-error",
        node_id=ctx.node_id,
        action=action,
        status="failed",
        diff=error_message[:2000],
    )
    return entry["entry_id"]

