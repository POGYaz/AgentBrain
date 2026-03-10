"""
BaseSubagent — every subagent in agents/ inherits from this class.
Enforces: MCP tool call contract (SRS §7.2), structured logging, retry policy,
post-action hook, and NodeResult return shape.
"""
import asyncio
import time
import os
from abc import ABC, abstractmethod
from uuid import uuid4

import httpx
import structlog
import yaml
from pathlib import Path
from pydantic import BaseModel
from typing import Literal, Optional
from hooks.on_error import on_error
from hooks.post_action import post_action

logger = structlog.get_logger()

# SRS §7.2 — tool call contract constants
TOOL_TIMEOUT_SECONDS = 10
RETRY_DELAY_SECONDS = 3


class TaskNode(BaseModel):
    """SRS §5.1 — TaskNode entity"""
    node_id: str
    subagent: str
    tool_call: str
    status: Literal["pending", "running", "done", "failed"] = "pending"
    result: Optional[dict] = None
    error: Optional[str] = None
    duration_ms: Optional[int] = None


class NodeResult(BaseModel):
    """Returned by every subagent.run() call to the Orchestrator"""
    node_id: str
    subagent: str
    status: Literal["done", "failed"]
    result: Optional[dict] = None
    error: Optional[str] = None
    duration_ms: int = 0
    summary: Optional[str] = None


class HookContext(BaseModel):
    session_id: str
    node_id: str


class BaseSubagent(ABC):
    """
    Inherit this in every file under agents/.
    Subclasses must set `name` and implement `_execute()`.
    """
    name: str = ""

    def __init__(self) -> None:
        self.system_prompt = self._load_prompt()

    def _load_prompt(self) -> str:
        """NFR-M3 — system prompts live in prompts/<name>.yaml, never hardcoded"""
        path = Path("prompts") / f"{self.name}.yaml"
        with open(path) as f:
            return yaml.safe_load(f)["system_prompt"]

    @abstractmethod
    async def _execute(self, node: TaskNode) -> dict:
        """
        Perform the actual MCP tool call(s) for this subagent.
        Must return a plain dict. Raise on failure — base class handles retry.
        """
        ...

    async def run(self, ctx: HookContext, node: TaskNode) -> NodeResult:
        """
        Public entry point called by the Orchestrator.
        Handles: timeout, retry-once (SRS §7.2), structured logging, NodeResult shape.
        """
        start = time.monotonic()
        node.status = "running"

        logger.info("subagent.start", subagent=self.name,
                    node_id=node.node_id, session_id=ctx.session_id)
        try:
            result = await self._call_with_retry(node)
            duration_ms = int((time.monotonic() - start) * 1000)
            await post_action(ctx, action=node.tool_call, result=result)
            logger.info("subagent.done", subagent=self.name,
                        node_id=node.node_id, duration_ms=duration_ms)
            return NodeResult(
                node_id=node.node_id, subagent=self.name,
                status="done", result=result, duration_ms=duration_ms,
            )
        except Exception as e:
            duration_ms = int((time.monotonic() - start) * 1000)
            await on_error(ctx, action=node.tool_call, error_message=str(e))
            logger.error("subagent.failed", subagent=self.name,
                         node_id=node.node_id, error=str(e), exc_info=True)
            return NodeResult(
                node_id=node.node_id, subagent=self.name,
                status="failed", error=str(e), duration_ms=duration_ms,
            )

    async def _call_with_retry(self, node: TaskNode) -> dict:
        """SRS §7.2 — retry once after 3s on timeout/5xx. No retry on 4xx."""
        try:
            return await asyncio.wait_for(self._execute(node), timeout=TOOL_TIMEOUT_SECONDS)
        except (asyncio.TimeoutError, httpx.HTTPStatusError) as e:
            if isinstance(e, httpx.HTTPStatusError) and e.response.status_code < 500:
                raise  # 4xx — do not retry
            await asyncio.sleep(RETRY_DELAY_SECONDS)
            return await asyncio.wait_for(self._execute(node), timeout=TOOL_TIMEOUT_SECONDS)
