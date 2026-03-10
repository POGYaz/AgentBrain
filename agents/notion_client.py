"""
Notion API client. Integration token from .env only (SRS §7.1).
NA-01 through NA-05: read, create, update, search, append to databases.
"""
from __future__ import annotations

import os
from typing import Any

import httpx

_NOTION_BASE = "https://api.notion.com/v1"
_VERSION = "2022-06-28"


def _headers() -> dict[str, str]:
    token = os.getenv("NOTION_API_KEY")
    if not token:
        raise ValueError("NOTION_API_KEY required in .env")
    return {
        "Authorization": f"Bearer {token}",
        "Notion-Version": _VERSION,
        "Content-Type": "application/json",
    }


def _get(path: str, params: dict | None = None) -> dict:
    with httpx.Client(timeout=15.0) as client:
        r = client.get(f"{_NOTION_BASE}{path}", params=params or {}, headers=_headers())
        r.raise_for_status()
        return r.json()


def _post(path: str, json: dict) -> dict:
    with httpx.Client(timeout=15.0) as client:
        r = client.post(f"{_NOTION_BASE}{path}", json=json, headers=_headers())
        r.raise_for_status()
        return r.json() if r.content else {}


def _patch(path: str, json: dict) -> dict:
    with httpx.Client(timeout=15.0) as client:
        r = client.patch(f"{_NOTION_BASE}{path}", json=json, headers=_headers())
        r.raise_for_status()
        return r.json()


# ---------------------------------------------------------------------------
# NA-01: Read from Second Brain workspace (page content + database rows)
# ---------------------------------------------------------------------------


def get_page(page_id: str) -> dict[str, Any]:
    """NA-01. Retrieve page properties (ID without dashes)."""
    pid = page_id.replace("-", "")
    return _get(f"/pages/{pid}")


def get_block_children(block_id: str, page_size: int = 100) -> dict[str, Any]:
    """NA-01. Get block children (page content)."""
    bid = block_id.replace("-", "")
    return _get(f"/blocks/{bid}/children", {"page_size": page_size})


def query_database(database_id: str, filter: dict | None = None, sorts: list | None = None, page_size: int = 100) -> dict[str, Any]:
    """NA-01. Query database rows. Returns results array."""
    did = database_id.replace("-", "")
    body = {"page_size": page_size}
    if filter:
        body["filter"] = filter
    if sorts:
        body["sorts"] = sorts
    return _post(f"/databases/{did}/query", body)


# ---------------------------------------------------------------------------
# NA-02: Create new pages and database entries
# ---------------------------------------------------------------------------


def create_page(parent: dict, properties: dict, children: list[dict] | None = None) -> dict[str, Any]:
    """NA-02. Create page under parent (page or database). parent: {page_id} or {database_id}."""
    body = {"parent": parent, "properties": properties}
    if children:
        body["children"] = children
    return _post("/pages", body)


def create_database_entry(database_id: str, properties: dict, children: list[dict] | None = None) -> dict[str, Any]:
    """NA-02. Create database row."""
    return create_page({"database_id": database_id.replace("-", "")}, properties, children)


# ---------------------------------------------------------------------------
# NA-03: Update page, append to database
# ---------------------------------------------------------------------------


def update_page(page_id: str, properties: dict) -> dict[str, Any]:
    """NA-03. Update page properties."""
    pid = page_id.replace("-", "")
    return _patch(f"/pages/{pid}", {"properties": properties})


def append_block_children(block_id: str, children: list[dict]) -> dict[str, Any]:
    """NA-03. Append blocks to a page or block."""
    bid = block_id.replace("-", "")
    return _patch(f"/blocks/{bid}/children", {"children": children})


# ---------------------------------------------------------------------------
# NA-04: Search by keyword, return ranked results (top 5)
# ---------------------------------------------------------------------------


def search(query: str, page_size: int = 5, filter: dict | None = None) -> dict[str, Any]:
    """NA-04. Search workspace; returns top N (default 5) relevant pages/databases."""
    body = {"query": query, "page_size": page_size}
    if filter:
        body["filter"] = filter
    return _post("/search", body)


# ---------------------------------------------------------------------------
# NA-05: Log daily accomplishments (append to database with timestamp)
# ---------------------------------------------------------------------------


def append_to_database(database_id: str, properties: dict[str, Any]) -> dict[str, Any]:
    """NA-05. Append one row; properties must match schema (e.g. title, date, select)."""
    return create_database_entry(database_id, properties)
