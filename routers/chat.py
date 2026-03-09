"""
Chat endpoint. SRS §6.1 — submit message to Orchestrator, streaming or full response.
"""
from __future__ import annotations

import json
import uuid
from collections.abc import AsyncGenerator

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from auth.dependencies import get_current_user
from core.errors import raise_api_error
from db.session_repo import get_session, touch_session
from schemas.chat import ChatRequest, ChatResponse, SubagentResult

router = APIRouter(prefix="/api/v1", tags=["chat"])


def _placeholder_response(request: ChatRequest, message_id: str) -> ChatResponse:
    """Placeholder agent: no orchestrator, static response. SRS §6.1 response shape."""
    content = f"Placeholder response for: {request.message[:80]}{'…' if len(request.message) > 80 else ''}"
    task_graph = {"nodes": [], "edges": []} if request.plan_mode else None
    return ChatResponse(
        session_id=str(request.session_id),
        message_id=message_id,
        content=content,
        task_graph=task_graph,
        subagent_results=[],
        audit_entries=[],
        error=None,
    )


async def _stream_placeholder(request: ChatRequest, message_id: str) -> AsyncGenerator[bytes, None]:
    """Yield NDJSON lines: content deltas then final 'done' event. FastAPI streaming best practice."""
    content = f"Placeholder response for: {request.message[:80]}{'…' if len(request.message) > 80 else ''}"
    # Simulate token stream: chunks of content
    chunk_size = max(1, len(content) // 4)
    for i in range(0, len(content), chunk_size):
        chunk = content[i : i + chunk_size]
        yield (json.dumps({"type": "delta", "content": chunk}) + "\n").encode("utf-8")
    # Final event with full response shape
    final = _placeholder_response(request, message_id)
    yield (json.dumps({"type": "done", **final.model_dump()}) + "\n").encode("utf-8")


@router.post("/chat")
async def chat(
    request: ChatRequest,
    current: dict = Depends(get_current_user),
):
    """
    Submit a user message; returns full JSON (stream=false) or NDJSON stream (stream=true).
    SRS §6.1 — Bearer JWT required; session_id must match token.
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
            _stream_placeholder(request, message_id),
            media_type="application/x-ndjson",
        )
    return _placeholder_response(request, message_id)
