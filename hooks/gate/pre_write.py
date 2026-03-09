"""
HK-02 — pre_write hook
Fires before any Notion or GCal write. Pauses graph via LangGraph interrupt().
Logs planned diff to audit trail before applying. (SRS §3.7)
"""
from langgraph.types import interrupt
from agents.base import HookContext


async def pre_write(ctx: HookContext, resource: str, before: dict, after: dict) -> bool:
    """
    Pause execution and surface a diff confirmation to the user.
    Returns True if the user confirms, False if cancelled.
    """
    decision = interrupt({
        "hook": "pre-write",
        "session_id": ctx.session_id,
        "resource": resource,
        "diff": {"before": before, "after": after},
        "options": ["confirm", "cancel"],
    })
    return decision == "confirm"
