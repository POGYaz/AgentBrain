# Calendar Agent — Cursor / SRS Reference

**SRS §3.2** | **Subagent ID:** `calendar` | **MCP:** Google Calendar (OAuth2)

## Capabilities (CA-01 – CA-05)

| ID   | Requirement | Tool call | Notes |
|------|-------------|-----------|--------|
| CA-01 | Read events for date range | `calendar.list_events` | Params: `start_date`, `end_date` |
| CA-02 | Create event (title, time, attendees) | `calendar.create_event` | Params: `title`, `start`, `end`, `attendees`; pre_write gate |
| CA-03 | Update event | `calendar.update_event` | Params: `event_id`, `patch`; pre_write gate |
| CA-03 | Delete event | `calendar.delete_event` | Params: `event_id`; pre_write gate |
| CA-04 | Find free slots | `calendar.find_free_slots` | Params: `duration_minutes`, `window_start`, `window_end` |
| CA-05 | Detect conflicts | `calendar.detect_conflicts` | Params: `start`, `end`; returns overlapping events |

## Implementation

- **Agent:** `agents/calendar_agent.py` (inherits `BaseSubagent`)
- **Client:** `agents/calendar_client.py` — Google Calendar API v3 over HTTP (google-auth + httpx); no `googleapiclient`
- **Prompt:** `prompts/calendar.yaml` (NFR-M3)
- **Write gate:** `hooks/gate/pre_write.py` for create/update/delete (HK-02)

## Env (from .env only)

- `GOOGLE_CALENDAR_CLIENT_ID`
- `GOOGLE_CALENDAR_CLIENT_SECRET`
- `GOOGLE_CALENDAR_REFRESH_TOKEN`
- `GOOGLE_CALENDAR_EMAIL` (optional, for display)

## Cursor MCP (.cursor/mcp.json)

The app uses the Calendar **API** directly. The **Google Calendar MCP** in `mcp.json` is for Cursor IDE (e.g. “list my events” in chat). Same OAuth credentials can be used for both.

## Testing connection

```bash
# From repo root with .env loaded
python -c "
from dotenv import load_dotenv; load_dotenv()
from agents.calendar_client import list_events
from datetime import datetime, timedelta
t = datetime.utcnow().date()
r = list_events((t + timedelta(days=1)).isoformat(), (t + timedelta(days=2)).isoformat())
print('Events tomorrow:', r['count'])
"
```

## Orchestrator

Registered in `agents/orchestrator.py` under `_REGISTRY["calendar"]`. Tool names in decompose/LLM output must match the `tool_call` values above.
