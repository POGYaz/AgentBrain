"""
Second Brain Agent — FastAPI app. SRS §6, §8.1.
Data flow §2.4: session → chat (message, plan_mode, stream) → orchestration → response.
"""
from dotenv import load_dotenv
load_dotenv()

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from config.database import init_db
from db.session_repo import prune_old_audit_entries
from routers import chat, sessions


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    prune_old_audit_entries(days=30)
    yield


app = FastAPI(
    title="Second Brain Agent API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(sessions.router)
app.include_router(chat.router)


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(_request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """SRS §6.3: error response with top-level error_code, error_message, subagent, retryable."""
    detail = exc.detail if isinstance(exc.detail, dict) else {"error_message": str(exc.detail)}
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error_code": detail.get("error_code", "internal_error"),
            "error_message": detail.get("error_message", "An error occurred."),
            "subagent": detail.get("subagent"),
            "retryable": detail.get("retryable", False),
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
    """Map validation errors to SRS §6.3 shape."""
    return JSONResponse(
        status_code=422,
        content={
            "error_code": "internal_error",
            "error_message": "Request validation failed.",
            "subagent": None,
            "retryable": False,
        },
    )
