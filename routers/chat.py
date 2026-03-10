"""
Chat endpoint. SRS §6.1 — submit message to Orchestrator, streaming or full response.
OA-02, OA-03, OA-06: orchestrator task graph, dispatch, Plan Mode.
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from collections.abc import AsyncGenerator

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from agents.orchestrator import run_async
from auth.dependencies import get_current_user
from core.errors import raise_api_error
from db.session_repo import create_message, get_audit_entry_ids_since, get_messages, get_session, touch_session
from schemas.chat import ChatRequest, ChatResponse, SubagentResult

router = APIRouter(prefix="/api/v1", tags=["chat"])


def _response_from_orchestrator(
    request: ChatRequest,
    message_id: str,
    task_graph: dict | None,
    content: str,
    subagent_results: list[dict],
    audit_entries: list[str],
) -> ChatResponse:
    """Build ChatResponse from orchestrator result. OA-06: plan_mode => task_graph only."""
    return ChatResponse(
        session_id=str(request.session_id),
        message_id=message_id,
        content=content,
        task_graph=task_graph,
        subagent_results=[SubagentResult(**r) for r in subagent_results],
        audit_entries=audit_entries,
        error=None,
    )


async def _stream_with_orchestrator(
    request: ChatRequest,
    message_id: str,
    request_started_at: str,
    history: list[dict],
) -> AsyncGenerator[bytes, None]:
    """Run orchestrator then stream NDJSON: deltas + done event."""
    yield (json.dumps({"type": "start", "message_id": message_id}) + "\n").encode("utf-8")
    task_graph, summary, subagent_results = await run_async(
        request.message,
        plan_mode=request.plan_mode,
        session_id=str(request.session_id),
        history=history,
    )
    if subagent_results:
        for item in subagent_results:
            label = item.get("id") or "agent"
            snippet = item.get("summary") or ""
            if snippet:
                yield (json.dumps({"type": "delta", "content": f"[{label}] {snippet}\n"}) + "\n").encode("utf-8")
    elif summary:
        chunk_size = max(1, len(summary) // 4)
        for i in range(0, len(summary), chunk_size):
            yield (json.dumps({"type": "delta", "content": summary[i : i + chunk_size]}) + "\n").encode("utf-8")
    create_message(
        session_id=str(request.session_id),
        role="assistant",
        content=summary,
        language=request.language,
        message_id=message_id,
    )
    audit_entries = get_audit_entry_ids_since(str(request.session_id), since_timestamp=request_started_at)
    final = _response_from_orchestrator(request, message_id, task_graph, summary, subagent_results, audit_entries)
    yield (json.dumps({"type": "done", **final.model_dump()}) + "\n").encode("utf-8")


@router.post("/chat")
async def chat(
    request: ChatRequest,
    current: dict = Depends(get_current_user),
):
    """
    Submit a user message; returns full JSON (stream=false) or NDJSON stream (stream=true).
    OA-06: plan_mode=true returns task graph only — no subagent execution.
    """
    if current["session_id"] != str(request.session_id):
        raise_api_error(403, "auth_failure", "Session does not match token.", retryable=False)
    session = get_session(str(request.session_id))
    if not session or session["status"] != "active":
        raise_api_error(401, "auth_failure", "Session not found or inactive.", retryable=False)
    request_started_at = datetime.now(timezone.utc).isoformat()
    touch_session(str(request.session_id))
    history = get_messages(str(request.session_id), limit=40)
    create_message(
        session_id=str(request.session_id),
        role="user",
        content=request.message,
        language=request.language,
    )

    message_id = str(uuid.uuid4())

    if request.stream:
        return StreamingResponse(
            _stream_with_orchestrator(
                request=request,
                message_id=message_id,
                request_started_at=request_started_at,
                history=history,
            ),
            media_type="application/x-ndjson",
        )

    task_graph, summary, subagent_results = await run_async(
        request.message,
        plan_mode=request.plan_mode,
        session_id=str(request.session_id),
        history=history,
    )
    content = summary if not request.plan_mode else "Plan ready. Review the task graph and run without plan_mode to execute."
    create_message(
        session_id=str(request.session_id),
        role="assistant",
        content=content,
        language=request.language,
        message_id=message_id,
    )
    audit_entries = get_audit_entry_ids_since(str(request.session_id), since_timestamp=request_started_at)
    return _response_from_orchestrator(request, message_id, task_graph, content, subagent_results, audit_entries)
