"""
Chat endpoint. SRS §6.1 — submit message to Orchestrator, streaming or full response.
OA-02, OA-03, OA-06: orchestrator task graph, dispatch, Plan Mode.
"""
from __future__ import annotations

import json
import uuid
from collections.abc import AsyncGenerator

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from agents.orchestrator import run_async
from auth.dependencies import get_current_user
from core.errors import raise_api_error
from db.session_repo import get_session, touch_session
from schemas.chat import ChatRequest, ChatResponse, SubagentResult

router = APIRouter(prefix="/api/v1", tags=["chat"])


def _response_from_orchestrator(
    request: ChatRequest,
    message_id: str,
    task_graph: dict | None,
    content: str,
    subagent_results: list[dict],
) -> ChatResponse:
    """Build ChatResponse from orchestrator result. OA-06: plan_mode => task_graph only."""
    return ChatResponse(
        session_id=str(request.session_id),
        message_id=message_id,
        content=content,
        task_graph=task_graph,
        subagent_results=[SubagentResult(**r) for r in subagent_results],
        audit_entries=[],
        error=None,
    )


async def _stream_with_orchestrator(request: ChatRequest, message_id: str) -> AsyncGenerator[bytes, None]:
    """Run orchestrator then stream NDJSON: deltas + done event."""
    task_graph, summary, subagent_results = await run_async(
        request.message,
        plan_mode=request.plan_mode,
        session_id=str(request.session_id),
    )
    # Optional: yield summary in chunks as "delta"
    if summary:
        chunk_size = max(1, len(summary) // 4)
        for i in range(0, len(summary), chunk_size):
            yield (json.dumps({"type": "delta", "content": summary[i : i + chunk_size]}) + "\n").encode("utf-8")
    final = _response_from_orchestrator(request, message_id, task_graph, summary, subagent_results)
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
    touch_session(str(request.session_id))

    message_id = str(uuid.uuid4())

    if request.stream:
        return StreamingResponse(
            _stream_with_orchestrator(request, message_id),
            media_type="application/x-ndjson",
        )

    task_graph, summary, subagent_results = await run_async(
        request.message,
        plan_mode=request.plan_mode,
        session_id=str(request.session_id),
    )
    content = summary if not request.plan_mode else "Plan ready. Review the task graph and run without plan_mode to execute."
    return _response_from_orchestrator(request, message_id, task_graph, content, subagent_results)
