# Skill: Add a New Subagent

Use this skill whenever you need to add a new domain subagent (Email, Notion, GitHub, Web Research, or any future domain) to the Second Brain Agent.

`agents/calendar_agent.py` is the canonical reference for every step below.

---

## Step 1 — Create the prompt YAML

**File to create:** `prompts/<name>.yaml`
**Reference file:** `prompts/calendar.yaml`

```bash
cp prompts/calendar.yaml prompts/<name>.yaml
```

Edit the copy:
- Set `agent:` to the new agent's name (must be lowercase, no spaces — e.g. `email`, `notion`, `github`, `research`)
- Rewrite `system_prompt:` to describe this agent's domain, its SRS capabilities (e.g. EA-01 through EA-05 for email), and its constraints
- Keep the `version:` field and update it when the prompt changes (NFR-M4)

```yaml
# prompts/email.yaml
version: "1.0"
agent: email

system_prompt: |
  You are the Email Agent for the Second Brain system.
  Your only role is to manage the user's Gmail via the Gmail MCP server.
  ...
```

The `name` field in `prompts/<name>.yaml` must exactly match the `name` class attribute you will set in Step 2.

---

## Step 2 — Create the agent file

**File to create:** `agents/<name>_agent.py`
**Reference file:** `agents/calendar_agent.py`

```bash
cp agents/calendar_agent.py agents/<name>_agent.py
```

Make these changes in the new file:

**a) Set `name` to match the YAML filename:**
```python
# agents/calendar_agent.py — reference
class CalendarAgent(BaseSubagent):
    name = "calendar"   # ← must match prompts/calendar.yaml and the SRS subagent id

# agents/email_agent.py — your new file
class EmailAgent(BaseSubagent):
    name = "email"      # ← must match prompts/email.yaml
```

**b) Replace the tool methods with the new domain's capabilities from the SRS:**
```python
# agents/calendar_agent.py defines: list_events, create_event, update_event,
# delete_event, find_free_slots, detect_conflicts  ← delete all of these

# agents/email_agent.py should define:
async def list_inbox(self, filter: dict) -> dict: ...   # EA-01
async def draft_reply(self, thread_id: str, context: str) -> dict: ...  # EA-02
async def send_email(self, ctx: HookContext, draft_id: str) -> dict: ...  # EA-03 — needs pre_send hook
async def label_email(self, ctx: HookContext, thread_id: str, label: str) -> dict: ...  # EA-04
```

**c) Update `_execute()` to route to the new tool methods:**
```python
# agents/calendar_agent.py — reference _execute() match block
match node.tool_call:
    case "calendar.list_events": ...
    case "calendar.find_free_slots": ...

# agents/email_agent.py
match node.tool_call:
    case "email.list_inbox": ...
    case "email.draft_reply": ...
    case "email.send_email": ...
```

**d) Update `_mcp_call()` to use the correct env var and MCP URL:**
```python
# agents/calendar_agent.py
mcp_url = os.environ["GCAL_MCP_URL"]

# agents/email_agent.py
mcp_url = os.environ["GMAIL_MCP_URL"]
```

**e) For write operations, import the correct gate hook:**
```python
# agents/calendar_agent.py uses pre_write for GCal mutations
from hooks.gate.pre_write import pre_write

# agents/email_agent.py uses pre_send for email sends (HK-01)
from hooks.gate.pre_send import pre_send

async def send_email(self, ctx: HookContext, draft_id: str) -> dict:
    confirmed = await pre_send(ctx, draft={"draft_id": draft_id})
    if not confirmed:
        return {"status": "cancelled"}
    return await self._mcp_call("gmail.send", {"draft_id": draft_id})
```

---

## Step 3 — Add the env var

**File to edit:** `.env` (dev) and Railway/Vercel environment settings (prod)

```bash
# .env — add the new MCP URL and any auth tokens
GMAIL_MCP_URL=http://localhost:3001/mcp
# OAuth tokens are never in .env — they go through the MCP server's own auth flow
```

The pattern from `agents/calendar_agent.py`:
```python
mcp_url = os.environ["GCAL_MCP_URL"]    # ← add equivalent for new agent
```

Every subagent has exactly one env var for its MCP URL. Auth tokens are handled inside the MCP server — they never appear in agent code.

---

## Step 4 — Register the agent in the Orchestrator

**File to edit:** `agents/orchestrator.py`

Add an import and register the new agent in the dispatch table:

```python
# agents/orchestrator.py — existing entries
from agents.calendar_agent import CalendarAgent

SUBAGENTS = {
    "calendar": CalendarAgent(),
    # ↓ add your new agent here
    "email":    EmailAgent(),
}
```

The Orchestrator routes `TaskNode.subagent` values to this dict. If you name the class attribute `name = "email"` and register it under key `"email"` here, routing is automatic.

---

## Step 5 — Register the MCP server in `.cursor/mcp.json`

**File to edit:** `.cursor/mcp.json` (create if it doesn't exist)

```json
{
  "mcpServers": {
    "google-calendar": {
      "command": "npx",
      "args": ["@modelcontextprotocol/server-google-calendar"],
      "env": { "GCAL_MCP_URL": "${GCAL_MCP_URL}" }
    },
    "gmail": {
      "command": "npx",
      "args": ["@modelcontextprotocol/server-gmail"],
      "env": { "GMAIL_MCP_URL": "${GMAIL_MCP_URL}" }
    }
  }
}
```

Each subagent maps to exactly one entry in `mcpServers`. The key name is the MCP provider's package name.

---

## Step 6 — Verify the new agent runs

```bash
# from the project root
python -c "
import asyncio
from agents.email_agent import EmailAgent
from agents.base import HookContext, TaskNode
from uuid import uuid4

async def test():
    agent = EmailAgent()
    ctx = HookContext(session_id=str(uuid4()), node_id=str(uuid4()))
    node = TaskNode(
        node_id=str(uuid4()),
        subagent='email',
        tool_call='email.list_inbox',
        result={'filter': {'unread': True}},
    )
    result = await agent.run(ctx, node)
    print(result)

asyncio.run(test())
"
```

Expected output shape (from `agents/base.py` `NodeResult`):
```json
{
  "node_id": "...",
  "subagent": "email",
  "status": "done",
  "result": { ... },
  "duration_ms": 342
}
```

If `status` is `"failed"`, check:
1. Is `prompts/email.yaml` present and has a `system_prompt` key?
2. Is `GMAIL_MCP_URL` set in `.env`?
3. Is the MCP server running (`npx @modelcontextprotocol/server-gmail`)?

---

## Checklist

Complete every item in order before considering the subagent done.

- [ ] `prompts/<name>.yaml` created — `agent:` field matches new class `name` attribute
- [ ] `prompts/<name>.yaml` — `system_prompt:` lists the SRS requirement IDs this agent covers (e.g. EA-01–EA-05)
- [ ] `agents/<name>_agent.py` created — class `name` attribute is lowercase, matches YAML filename
- [ ] `agents/<name>_agent.py` — `_execute()` match block covers every `tool_call` value the Orchestrator will send
- [ ] `agents/<name>_agent.py` — `_mcp_call()` reads MCP URL from `os.environ`, not hardcoded
- [ ] Write operations use the correct gate hook (`pre_write` for GCal/Notion, `pre_send` for email)
- [ ] New env var added to `.env` and documented in `README` / environment config
- [ ] Agent registered in `SUBAGENTS` dict in `agents/orchestrator.py`
- [ ] MCP server entry added to `.cursor/mcp.json`
- [ ] Manual smoke test passes — `status: "done"` returned from `agent.run()`
- [ ] Agent returns `NodeResult(status="failed")` cleanly when MCP is unreachable (kill the server and re-run)
