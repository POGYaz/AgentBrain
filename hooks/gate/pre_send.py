"""
HK-01 — pre_send hook (SRS §3.7)
Fires before any email send. Blocks until user explicitly confirms. EA-03 critical.
"""
import json

from langgraph.types import interrupt
from agents.base import HookContext
from db.session_repo import create_audit_entry


async def pre_send(ctx: HookContext, draft: dict) -> bool:
    """
    Block send and surface confirmation to the user. EA-03: no email sent without this.
    Returns True if user confirms, False if cancelled.
    """
    create_audit_entry(
        session_id=ctx.session_id,
        hook_id="pre-send",
        node_id=ctx.node_id,
        action="proposed:gmail.send",
        status="success",
        diff=json.dumps(draft, ensure_ascii=False)[:2000],
    )
    decision = interrupt({
        "hook": "pre-send",
        "session_id": ctx.session_id,
        "node_id": ctx.node_id,
        "resource": "gmail.send",
        "draft": draft,
        "options": ["confirm", "cancel"],
    })
    confirmed = decision == "confirm"
    create_audit_entry(
        session_id=ctx.session_id,
        hook_id="pre-send",
        node_id=ctx.node_id,
        action="decision:gmail.send",
        status="success" if confirmed else "cancelled",
        diff=None,
    )
    return confirmed
