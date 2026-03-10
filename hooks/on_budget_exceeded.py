"""
HK-05 — on-budget-exceeded hook.
Runs when orchestrator halts planned tasks due to tool-call budget.
"""
from __future__ import annotations

from db.session_repo import create_audit_entry


async def on_budget_exceeded(session_id: str, message: str) -> str:
    entry = create_audit_entry(
        session_id=session_id,
        hook_id="on-budget-exceeded",
        node_id=None,
        action="budget_exceeded",
        status="failed",
        diff=message[:2000],
    )
    return entry["entry_id"]

