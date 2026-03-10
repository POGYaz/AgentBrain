"""
Web Research Agent — SRS §3.6 (WA-01 through WA-04).
Direct web search and fetch via agents/web_research_client.py.
"""
from __future__ import annotations

import asyncio

from agents.base import BaseSubagent, TaskNode
from agents import web_research_client


class WebResearchAgent(BaseSubagent):
    name = "research"

    async def search_web(self, query: str, max_results: int = 5) -> dict:
        return await asyncio.to_thread(web_research_client.search_web, query, max_results)

    async def fetch_url(self, url: str, max_chars: int = 4000) -> dict:
        return await asyncio.to_thread(web_research_client.fetch_url, url, max_chars)

    async def _execute(self, node: TaskNode) -> dict:
        params = node.result or {}
        match node.tool_call:
            case "research.search_web":
                return await self.search_web(
                    query=params.get("query", ""),
                    max_results=params.get("max_results", 5),
                )
            case "research.fetch_url":
                return await self.fetch_url(
                    url=params["url"],
                    max_chars=params.get("max_chars", 4000),
                )
            case _:
                raise ValueError(f"WebResearchAgent: unknown tool_call '{node.tool_call}'")

