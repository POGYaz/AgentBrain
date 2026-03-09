# Email Agent — Cursor / SRS Reference

**SRS §3.3** | **Subagent ID:** `email` | **MCP/API:** Gmail API (OAuth2)

## Capabilities (EA-01 – EA-05)

| ID   | Requirement | Tool call | Notes |
|------|-------------|-----------|--------|
| EA-01 | Retrieve and summarize inbox by filter | `email.list_inbox` | Params: `q` (e.g. is:unread, from:x), `max_results` |
| EA-02 | Draft reply from context | `email.draft_reply` | Params: `to`, `subject`, `body`, `reply_to_thread_id`; stored in Drafts |
| EA-03 | Send only after confirmation | `email.send_email`, `email.send_message` | **Critical:** pre_send (HK-01) blocks until user confirms; never send without it |
| EA-04 | Label or archive | `email.modify_labels`, `email.archive` | Params: `message_id`, `add_label_ids`, `remove_label_ids` |
| EA-05 | Never expose credentials | — | All Gmail access via .env only; credentials never in tool params or prompt |

## Implementation

- **Agent:** `agents/email_agent.py` (BaseSubagent)
- **Client:** `agents/gmail_client.py` — Gmail API v1 over HTTP (google-auth + httpx)
- **Prompt:** `prompts/email.yaml` (NFR-M3)
- **Send gate:** `hooks/gate/pre_send.py` (HK-01) — EA-03: no send without confirmation

## Env (.env only, EA-05)

- `GMAIL_CLIENT_ID`
- `GMAIL_CLIENT_SECRET`
- `GMAIL_REFRESH_TOKEN`
- `GMAIL_USER_EMAIL` (optional)

## Cursor MCP (.cursor/mcp.json)

The app uses the Gmail **API** directly. The Gmail MCP in `mcp.json` is for Cursor IDE. Same OAuth credentials.

## Test connection (3 unread)

```bash
python -c "
from dotenv import load_dotenv; load_dotenv()
from agents.gmail_client import list_inbox
r = list_inbox(q='is:unread', max_results=3)
print('Unread:', r['count'])
"
```

## Orchestrator

Registered in `agents/orchestrator.py` as `_REGISTRY["email"]`. Tool names must match above.
