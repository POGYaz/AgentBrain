"""
Session CRUD and audit. SRS §6.2 Session Endpoints.
"""
from __future__ import annotations

import os

from fastapi import APIRouter, Depends, status
from fastapi.responses import Response

from auth.dependencies import get_current_user
from core.errors import raise_api_error
from db.session_repo import close_session, create_session, get_audit_entries, get_messages, get_session, touch_session
from schemas.session import AuditEntryResponse, SessionCreateResponse, SessionDetailResponse, SessionMessageResponse
from auth.jwt_handler import create_access_token, create_refresh_token

router = APIRouter(prefix="/api/v1/sessions", tags=["sessions"])

DEFAULT_USER_ID = os.getenv("USER_ID", "default")


@router.post("", response_model=SessionCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_new_session() -> SessionCreateResponse:
    """Create a new session. Returns session_id and JWT (access + refresh). No auth required."""
    session = create_session(DEFAULT_USER_ID)
    access_token, expires_in = create_access_token(session["session_id"], session["user_id"])
    refresh_token = create_refresh_token(session["session_id"], session["user_id"])
    return SessionCreateResponse(
        session_id=session["session_id"],
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=expires_in,
    )


@router.get("/{session_id}", response_model=SessionDetailResponse)
async def get_session_by_id(
    session_id: str,
    current: dict = Depends(get_current_user),
) -> SessionDetailResponse:
    """Get session metadata. JWT session_id must match path."""
    if current["session_id"] != session_id:
        raise_api_error(403, "auth_failure", "Cannot access another session.", retryable=False)
    session = get_session(session_id)
    if not session:
        raise_api_error(404, "not_found", "Session not found.", retryable=False)
    touch_session(session_id)
    messages = get_messages(session_id, limit=200)
    return SessionDetailResponse(
        session_id=session["session_id"],
        user_id=session["user_id"],
        created_at=session["created_at"],
        last_active=session["last_active"],
        status=session["status"],
        messages=[SessionMessageResponse(**m) for m in messages],
    )


@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def close_session_by_id(
    session_id: str,
    current: dict = Depends(get_current_user),
) -> Response:
    """Close and expire the session. JWT session_id must match path."""
    if current["session_id"] != session_id:
        raise_api_error(403, "auth_failure", "Cannot close another session.", retryable=False)
    ok = close_session(session_id)
    if not ok:
        raise_api_error(404, "not_found", "Session not found or already closed.", retryable=False)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{session_id}/audit", response_model=list[AuditEntryResponse])
async def get_session_audit(
    session_id: str,
    current: dict = Depends(get_current_user),
) -> list[AuditEntryResponse]:
    """Retrieve the audit log for this session. JWT session_id must match path."""
    if current["session_id"] != session_id:
        raise_api_error(403, "auth_failure", "Cannot access another session's audit.", retryable=False)
    entries = get_audit_entries(session_id)
    return [AuditEntryResponse(**e) for e in entries]
