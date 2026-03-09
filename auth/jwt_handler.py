"""
JWT create/verify. NFR-S3: 24-hour expiry, refresh token support.
"""
from __future__ import annotations

import os
from datetime import datetime, timezone, timedelta
from typing import Any

import jwt

JWT_SECRET = os.getenv("JWT_SECRET", "")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_SECONDS = 86400  # 24 hours
REFRESH_TOKEN_EXPIRE_DAYS = 7


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def create_access_token(session_id: str, user_id: str) -> tuple[str, int]:
    expire = _now_utc() + timedelta(seconds=ACCESS_TOKEN_EXPIRE_SECONDS)
    payload: dict[str, Any] = {
        "sub": user_id,
        "session_id": session_id,
        "type": "access",
        "exp": expire,
    }
    token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
    return token, ACCESS_TOKEN_EXPIRE_SECONDS


def create_refresh_token(session_id: str, user_id: str) -> str:
    expire = _now_utc() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    payload = {
        "sub": user_id,
        "session_id": session_id,
        "type": "refresh",
        "exp": expire,
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def verify_token(token: str) -> dict[str, Any] | None:
    if not JWT_SECRET:
        return None
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.PyJWTError:
        return None


def verify_access_token(token: str) -> dict[str, Any] | None:
    payload = verify_token(token)
    if payload and payload.get("type") == "access":
        return payload
    return None
