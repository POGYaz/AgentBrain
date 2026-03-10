"""
Session API request/response schemas. SRS §5.1, §6.2.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class SessionCreateResponse(BaseModel):
    """POST /api/v1/sessions — create session and return JWT."""

    session_id: str
    access_token: str
    refresh_token: str
    expires_in: int = Field(description="Access token TTL in seconds (24h = 86400)")


class SessionDetailResponse(BaseModel):
    """GET /api/v1/sessions/:id — session metadata."""

    session_id: str
    user_id: str
    created_at: str
    last_active: str
    status: Literal["active", "expired", "closed"]
    messages: list["SessionMessageResponse"] = Field(default_factory=list)


class SessionMessageResponse(BaseModel):
    message_id: str
    session_id: str
    role: Literal["user", "assistant"]
    content: str
    language: Literal["en", "ar", "auto"]
    timestamp: str


class AuditEntryResponse(BaseModel):
    """Single audit log entry. SRS §5.2."""

    entry_id: str
    session_id: str
    hook_id: str
    node_id: str | None
    action: str
    timestamp: str
    diff: str | None
    status: Literal["success", "failed", "cancelled"]
