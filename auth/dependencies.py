"""
FastAPI auth dependency: require valid JWT and session. SRS §6.1.
"""
from __future__ import annotations

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from auth.jwt_handler import verify_access_token
from core.errors import raise_api_error
from db.session_repo import get_session

security = HTTPBearer(auto_error=False)


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
) -> dict:
    """Validate Bearer JWT and return session_id + user_id. Raises 401 on invalid/missing."""
    if not credentials or credentials.credentials is None:
        raise_api_error(401, "auth_failure", "Missing or invalid authorization header.", retryable=False)
    payload = verify_access_token(credentials.credentials)
    if not payload:
        raise_api_error(401, "auth_failure", "Invalid or expired token.", retryable=False)
    session_id = payload.get("session_id")
    user_id = payload.get("sub")
    if not session_id or not user_id:
        raise_api_error(401, "auth_failure", "Invalid token payload.", retryable=False)
    session = get_session(session_id)
    if not session:
        raise_api_error(401, "auth_failure", "Session not found or closed.", retryable=False)
    if session["status"] != "active":
        raise_api_error(401, "auth_failure", "Session is no longer active.", retryable=False)
    return {"session_id": session_id, "user_id": user_id}
