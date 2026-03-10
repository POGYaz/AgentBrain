"""
HK-01 — pre_send hook (SRS §3.7)
Fires before any email send. Blocks until user explicitly confirms. EA-03 critical.
"""
from langgraph.types import interrupt
from agents.base import HookContext


async def pre_send(ctx: HookContext, draft: dict) -> bool:
    """
    Block send and surface confirmation to the user. EA-03: no email sent without this.
    Returns True if user confirms, False if cancelled.
    """
    decision = interrupt({
        "hook": "pre-send",
        "session_id": ctx.session_id,
        "node_id": ctx.node_id,
        "resource": "gmail.send",
        "draft": draft,
        "options": ["confirm", "cancel"],
    })
    return decision == "confirm"
