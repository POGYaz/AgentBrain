"""
HK-02 — pre_write hook
Fires before any Notion or GCal write. Pauses graph via LangGraph interrupt().
Logs planned diff to audit trail before applying. (SRS §3.7)
"""
import json

from langgraph.types import interrupt
from agents.base import HookContext
from db.session_repo import create_audit_entry


async def pre_write(ctx: HookContext, resource: str, before: dict, after: dict) -> bool:
    """
    Pause execution and surface a diff confirmation to the user.
    Returns True if the user confirms, False if cancelled.
    """
    create_audit_entry(
        session_id=ctx.session_id,
        hook_id="pre-write",
        node_id=ctx.node_id,
        action=f"proposed:{resource}",
        status="success",
        diff=json.dumps({"before": before, "after": after}, ensure_ascii=False)[:2000],
    )
    decision = interrupt({
        "hook": "pre-write",
        "session_id": ctx.session_id,
        "resource": resource,
        "diff": {"before": before, "after": after},
        "options": ["confirm", "cancel"],
    })
    confirmed = decision == "confirm"
    create_audit_entry(
        session_id=ctx.session_id,
        hook_id="pre-write",
        node_id=ctx.node_id,
        action=f"decision:{resource}",
        status="success" if confirmed else "cancelled",
        diff=None,
    )
    return confirmed
