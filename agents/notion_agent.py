"""
Notion Agent — SRS §3.4 (NA-01 through NA-05)
Notion API via agents/notion_client. Integration token from .env only.
Writes gated by pre_write (HK-02).
"""
from __future__ import annotations

import asyncio
from typing import Any

from agents.base import BaseSubagent, HookContext, TaskNode
from agents import notion_client
from hooks.gate.pre_write import pre_write


class NotionAgent(BaseSubagent):
    name = "notion"

    # ------------------------------------------------------------------ #
    # NA-01: Read from Second Brain (page content + database rows)       #
    # ------------------------------------------------------------------ #

    async def read_page(self, page_id: str) -> dict:
        """NA-01. Returns page properties."""
        return await asyncio.to_thread(notion_client.get_page, page_id)

    async def get_block_children(self, block_id: str, page_size: int = 100) -> dict:
        """NA-01. Page content as blocks."""
        return await asyncio.to_thread(notion_client.get_block_children, block_id, page_size)

    async def query_database(self, database_id: str, filter: dict | None = None, sorts: list | None = None, page_size: int = 100) -> dict:
        """NA-01. Database rows."""
        return await asyncio.to_thread(notion_client.query_database, database_id, filter, sorts, page_size)

    # ------------------------------------------------------------------ #
    # NA-02: Create new pages and database entries (pre_write)            #
    # ------------------------------------------------------------------ #

    async def create_page(self, ctx: HookContext, parent: dict, properties: dict, children: list[dict] | None = None) -> dict:
        """NA-02. New page under parent. pre_write gate."""
        confirmed = await pre_write(ctx, resource="notion.page", before={}, after={"parent": parent, "properties": properties})
        if not confirmed:
            return {"status": "cancelled"}
        return await asyncio.to_thread(notion_client.create_page, parent, properties, children)

    async def create_database_entry(self, ctx: HookContext, database_id: str, properties: dict, children: list[dict] | None = None) -> dict:
        """NA-02. New database row. pre_write gate."""
        confirmed = await pre_write(ctx, resource="notion.database_entry", before={}, after={"database_id": database_id, "properties": properties})
        if not confirmed:
            return {"status": "cancelled"}
        return await asyncio.to_thread(notion_client.create_database_entry, database_id, properties, children)

    # ------------------------------------------------------------------ #
    # NA-03: Update page, append to database (pre_write)                  #
    # ------------------------------------------------------------------ #

    async def update_page(self, ctx: HookContext, page_id: str, properties: dict) -> dict:
        """NA-03. Update page properties. pre_write gate."""
        confirmed = await pre_write(ctx, resource="notion.page", before={}, after={"page_id": page_id, "properties": properties})
        if not confirmed:
            return {"status": "cancelled"}
        return await asyncio.to_thread(notion_client.update_page, page_id, properties)

    async def append_block_children(self, ctx: HookContext, block_id: str, children: list[dict]) -> dict:
        """NA-03. Append blocks. pre_write gate."""
        confirmed = await pre_write(ctx, resource="notion.blocks", before={}, after={"block_id": block_id, "children_count": len(children)})
        if not confirmed:
            return {"status": "cancelled"}
        return await asyncio.to_thread(notion_client.append_block_children, block_id, children)

    # ------------------------------------------------------------------ #
    # NA-04: Search by keyword (top 5)                                    #
    # ------------------------------------------------------------------ #

    async def search(self, query: str, page_size: int = 5) -> dict:
        """NA-04. Ranked search results."""
        return await asyncio.to_thread(notion_client.search, query, page_size)

    # ------------------------------------------------------------------ #
    # NA-05: Log accomplishments (append to database; pre_write)        #
    # ------------------------------------------------------------------ #

    async def append_to_database(self, ctx: HookContext, database_id: str, properties: dict) -> dict:
        """NA-05. Append row (e.g. daily accomplishment). pre_write gate."""
        confirmed = await pre_write(ctx, resource="notion.database_entry", before={}, after={"database_id": database_id, "properties": properties})
        if not confirmed:
            return {"status": "cancelled"}
        return await asyncio.to_thread(notion_client.append_to_database, database_id, properties)

    # ------------------------------------------------------------------ #
    # BaseSubagent: route tool_call                                        #
    # ------------------------------------------------------------------ #

    async def _execute(self, node: TaskNode) -> dict:
        params = node.result or {}
        session_id = params.get("session_id", "")
        ctx = HookContext(session_id=session_id, node_id=node.node_id)
        match node.tool_call:
            case "notion.read_page":
                return await self.read_page(params["page_id"])
            case "notion.get_block_children":
                return await self.get_block_children(params["block_id"], params.get("page_size", 100))
            case "notion.query_database":
                return await self.query_database(
                    params["database_id"],
                    filter=params.get("filter"),
                    sorts=params.get("sorts"),
                    page_size=params.get("page_size", 100),
                )
            case "notion.create_page":
                return await self.create_page(ctx, params["parent"], params["properties"], params.get("children"))
            case "notion.create_database_entry":
                return await self.create_database_entry(ctx, params["database_id"], params["properties"], params.get("children"))
            case "notion.update_page":
                return await self.update_page(ctx, params["page_id"], params["properties"])
            case "notion.append_block_children":
                return await self.append_block_children(ctx, params["block_id"], params["children"])
            case "notion.search":
                return await self.search(params.get("query", ""), params.get("page_size", 5))
            case "notion.append_to_database":
                return await self.append_to_database(ctx, params["database_id"], params["properties"])
            case _:
                raise ValueError(f"NotionAgent: unknown tool_call '{node.tool_call}'")
