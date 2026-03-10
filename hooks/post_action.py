"""
HK-03 — post-action hook.
Runs after successful tool execution and appends audit entry.
"""
from __future__ import annotations

import json
from typing import Any

from db.session_repo import create_audit_entry


async def post_action(ctx: Any, action: str, result: dict[str, Any]) -> str:
    entry = create_audit_entry(
        session_id=ctx.session_id,
        hook_id="post-action",
        node_id=ctx.node_id,
        action=action,
        status="success",
        diff=json.dumps(result, ensure_ascii=False)[:2000],
    )
    return entry["entry_id"]

