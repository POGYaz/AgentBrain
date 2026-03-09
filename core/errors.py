"""
SRS §6.3 — consistent error response contract.
"""
from fastapi import HTTPException
from typing import Literal

ErrorCode = Literal[
    "auth_failure",
    "rate_limit",
    "not_found",
    "timeout",
    "budget_exceeded",
    "internal_error",
]


def raise_api_error(
    status: int,
    code: ErrorCode,
    message: str,
    subagent: str | None = None,
    retryable: bool = False,
) -> None:
    raise HTTPException(
        status_code=status,
        detail={
            "error_code": code,
            "error_message": message,
            "subagent": subagent,
            "retryable": retryable,
        },
    )
