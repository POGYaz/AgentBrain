"""
Chat endpoint request/response schemas. SRS §6.1.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """POST /api/v1/chat — request body."""

    session_id: str
    message: str = Field(..., max_length=4096)
    language: Literal["en", "ar", "auto"] = "auto"
    plan_mode: bool = False
    stream: bool = True


class SubagentResult(BaseModel):
    """Per-subagent status and summary in ChatResponse."""

    id: str
    status: Literal["pending", "running", "done", "failed"]
    summary: str | None = None


class ChatErrorDetail(BaseModel):
    """Error details when the overall request failed. SRS §6.3."""

    error_code: str
    error_message: str
    subagent: str | None = None
    retryable: bool = False


class ChatResponse(BaseModel):
    """POST /api/v1/chat — response body (non-stream)."""

    session_id: str
    message_id: str
    content: str
    task_graph: dict | None = None
    subagent_results: list[SubagentResult] = []
    audit_entries: list[str] = []
    error: ChatErrorDetail | None = None
