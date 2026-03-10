# Notion Agent — Cursor / SRS Reference

**SRS §3.4** | **Subagent ID:** `notion` | **API:** Notion REST (Integration Token)

## Capabilities (NA-01 – NA-05)

| ID   | Requirement | Tool call | Notes |
|------|-------------|-----------|--------|
| NA-01 | Read from Second Brain workspace | `notion.read_page`, `notion.get_block_children`, `notion.query_database` | Page properties, block content, database rows |
| NA-02 | Create new pages and database entries | `notion.create_page`, `notion.create_database_entry` | pre_write (HK-02) gate |
| NA-03 | Update pages, append to databases | `notion.update_page`, `notion.append_block_children` | pre_write gate |
| NA-04 | Search by keyword, ranked results | `notion.search` | Params: `query`, `page_size` (default 5) |
| NA-05 | Sync goals, log accomplishments | `notion.append_to_database` | Append row to a database; pre_write gate |

## Implementation

- **Agent:** `agents/notion_agent.py` (BaseSubagent)
- **Client:** `agents/notion_client.py` — Notion API v1 over HTTP (NOTION_API_KEY + Notion-Version)
- **Prompt:** `prompts/notion.yaml` (NFR-M3)
- **Write gate:** `hooks/gate/pre_write.py` (HK-02) for all creates/updates/appends

## Env (.env only)

- `NOTION_API_KEY` (Integration token)
- `NOTION_DATABASE_ID` (optional default for .cursor/mcp.json; agent accepts database_id per call)

## Connection test (Build Log)

Notion MCP was used to fetch the Build Log page and its data source; connection confirmed. Build Log database ID: `88dd57743bb24a30938e96361a44a5d9` (data source: `collection://bea972cb-a20b-4344-8bf0-d3671ee35c75`). The app uses the same token via `notion_client` for NA-01–NA-05.

## Orchestrator

Registered in `agents/orchestrator.py` as `_REGISTRY["notion"]`. Tool names must match above.
