# GitHub Agent — Cursor / SRS Reference

**SRS §3.5** | **Subagent ID:** `github` | **API:** GitHub REST (PAT from .env)

## Capabilities (GA-01 – GA-04)

| ID   | Requirement | Tool call | Notes |
|------|-------------|-----------|--------|
| GA-01 | Fetch recent commit activity | `github.list_commits` | Params: `owner`, `repo`, optional `sha`, `since`, `until`, `per_page`, `page` |
| GA-02 | Summarize open PRs and issues | `github.list_pull_requests`, `github.list_issues` | Params: `owner`, `repo`, `state`, `per_page` |
| GA-03 | Developer activity report | `github.get_activity_report` | Params: `owner`, `repo`, `since`, optional `until`, `per_page_commits` |
| GA-04 | Repository structure | `github.get_repo_contents`, `github.get_repo_tree` | Contents: `path`; tree: `tree_sha`, `recursive` |

## Implementation

- **Agent:** `agents/github_agent.py` (BaseSubagent)
- **Client:** `agents/github_client.py` — GitHub REST API (GITHUB_PERSONAL_ACCESS_TOKEN from .env)
- **Prompt:** `prompts/github.yaml` (NFR-M3)
- **Read-only:** No writes; no pre_write hook.

## Env (.env only)

- `GITHUB_PERSONAL_ACCESS_TOKEN` (classic or fine-grained with repo read)

## Connection test

Tested via `github_client.list_commits("POGYaz", "AgentBrain", per_page=5)` with `load_dotenv()`; commits returned successfully. GitHub MCP is configured in `.cursor/mcp.json` (Docker: `ghcr.io/github/github-mcp-server`) for use inside Cursor when the Docker MCP is running.

## Orchestrator

Registered in `agents/orchestrator.py` as `_REGISTRY["github"]`. Tool names must match above.
