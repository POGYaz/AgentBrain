# Skill: Add a New Cursor Hook

Use this skill when you need to add a new Cursor-level hook to the Second Brain Agent.

All existing hooks live in `.cursor/hooks.json` (config) and `.cursor/hooks/` (scripts).
Use `pre-send.py` and `post-action.py` as the reference examples throughout.

---

## What lives where

```
.cursor/
├── hooks.json            ← the only config file Cursor reads
└── hooks/
    ├── pre-send.py       ← HK-01: gate hook, fires beforeMCPExecution on Gmail send
    ├── pre-write.py      ← HK-02: gate hook, fires beforeMCPExecution on GCal/Notion writes
    ├── post-action.py    ← HK-03: audit hook, fires afterMCPExecution on every MCP call
    └── on-error.py       ← HK-04: error hook, fires postToolUseFailure on any tool failure
```

Cursor watches `.cursor/hooks.json` and reloads it on every save — no restart needed.

---

## Step 1 — Choose the right Cursor event

Pick the event based on what your hook needs to do:

| You want to… | Use this event | Gate or observe? |
|---|---|---|
| Block / confirm before an MCP tool runs | `beforeMCPExecution` | Gate (`permission: "ask"` or `"deny"`) |
| Log after every MCP tool completes | `afterMCPExecution` | Observe (no permission output) |
| Log after any tool fails | `postToolUseFailure` | Observe |
| Block a shell command | `beforeShellExecution` | Gate |
| Audit any tool use (read/write/shell) | `preToolUse` / `postToolUse` | Gate or observe |
| Set up context at session start | `sessionStart` | Inject (`additional_context`, `env`) |

**Reference:** `pre-send.py` uses `beforeMCPExecution` + `"permission": "ask"`.
**Reference:** `post-action.py` uses `afterMCPExecution` and returns `{}`.

---

## Step 2 — Add the entry to `.cursor/hooks.json`

**File to edit:** `.cursor/hooks.json`

Open the file. It already contains:

```json
{
  "version": 1,
  "hooks": {
    "beforeMCPExecution": [ ... ],
    "afterMCPExecution":  [ ... ],
    "postToolUseFailure": [ ... ]
  }
}
```

Append your new entry to the correct event array. Follow this exact structure:

```json
{
  "command":    "python .cursor/hooks/<your-hook>.py",
  "matcher":    "<tool_name_pattern|pattern2>",
  "failClosed": true,
  "timeout":    30
}
```

**`command`** — always `python .cursor/hooks/<name>.py`. Paths are relative to the project root.
Never use `./hooks/` — that resolves to `/hooks/` from the root.

**`matcher`** — a `|`-separated regex matched against `tool_name` for `beforeMCPExecution` / `afterMCPExecution`,
or against the shell command string for `beforeShellExecution`.
Leave it out to match every invocation of that event.

**`failClosed`** — set to `true` for any gate hook (pre-send, pre-write). This means: if the script crashes or times out, the MCP call is **blocked** rather than allowed through. Never omit this on security-critical hooks.

**`failClosed`** — omit or set to `false` for audit-only hooks (post-action, on-error) where a crash should not block the agent.

**`timeout`** — 30s for gate hooks (user may take time to confirm), 10s for audit hooks.

**Concrete example — adding `on-budget-exceeded` (HK-05):**

```json
"preToolUse": [
  {
    "command":  "python .cursor/hooks/on-budget.py",
    "matcher":  "Shell|MCP",
    "failClosed": false,
    "timeout":  5
  }
]
```

---

## Step 3 — Create the hook script in `.cursor/hooks/`

**File to create:** `.cursor/hooks/<your-hook>.py`
**Reference file:** `.cursor/hooks/pre-send.py` (gate) or `.cursor/hooks/post-action.py` (audit)

Every script follows the same pattern:

```python
#!/usr/bin/env python3
import json
import sys

def main() -> None:
    payload = json.load(sys.stdin)   # always read from stdin

    # ... your logic here ...

    print(json.dumps(response))      # always write one JSON object to stdout

if __name__ == "__main__":
    main()
```

**For a gate hook** (`beforeMCPExecution`, `beforeShellExecution`, `preToolUse`):
Output must include `permission`:

```python
# Allow through
print(json.dumps({"permission": "allow"}))

# Ask the user — Cursor shows user_message as a confirmation dialog
print(json.dumps({
    "permission": "ask",
    "user_message": "Human-readable description of what is about to happen",
    "agent_message": "Message fed back to the agent if denied",
}))

# Hard block — exit code 2 also blocks (Claude Code compatibility)
print(json.dumps({
    "permission": "deny",
    "user_message": "Reason the action was blocked",
    "agent_message": "Reason the action was blocked",
}))
```

**For an audit hook** (`afterMCPExecution`, `postToolUse`, `postToolUseFailure`):
Output is optional — return `{}` or omit stdout if you have nothing to inject:

```python
# Write your audit entry, then:
print(json.dumps({}))
```

**Reading MCP tool input** — `tool_input` arrives as a JSON string, not a dict. Parse it:

```python
# As seen in pre-send.py and pre-write.py
raw_input: str = payload.get("tool_input", "{}")
tool_input: dict = json.loads(raw_input) if isinstance(raw_input, str) else raw_input
```

**Appending to a log file** — as seen in `post-action.py` and `on-error.py`:

```python
from pathlib import Path
from datetime import datetime, timezone

LOG_PATH = Path("logs/<hook-name>.jsonl")

entry = {
    "timestamp":  datetime.now(timezone.utc).isoformat(),
    "hook_id":    "<hook-name>",
    "tool_name":  payload.get("tool_name"),
    # ... your fields
}

LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
with open(LOG_PATH, "a") as f:
    f.write(json.dumps(entry) + "\n")
```

---

## Step 4 — Test the script manually before enabling it in hooks.json

Run the script by piping fake Cursor input directly to it. Do this **before** saving `hooks.json`.

**Test a gate hook (e.g. a new pre-write variant):**

```bash
echo '{"tool_name":"calendar_create_event","tool_input":"{\"title\":\"Team sync\",\"start\":\"2026-03-10T10:00:00\"}","conversation_id":"test-123","generation_id":"gen-456","hook_event_name":"beforeMCPExecution"}' | python .cursor/hooks/pre-write.py
```

Expected output:
```json
{"permission": "ask", "user_message": "Second Brain wants to write to Google Calendar — create event.\n\nChanges:\n  title: Team sync\n  start: 2026-03-10T10:00:00\n\nApprove or deny?", "agent_message": "Write blocked by pre-write hook (HK-02). Waiting for user confirmation before writing to Google Calendar — create event."}
```

**Test an audit hook (e.g. post-action):**

```bash
echo '{"tool_name":"calendar_list_events","tool_input":"{}","result_json":"{\"events\":[]}","duration":342,"conversation_id":"test-123","generation_id":"gen-456"}' | python .cursor/hooks/post-action.py
```

Then verify the log was written:

```bash
cat logs/audit.jsonl
```

**Test an error hook:**

```bash
echo '{"tool_name":"gmail_send","error_message":"OAuth token expired","failure_type":"permission_denied","duration":120,"conversation_id":"test-123","is_interrupt":false}' | python .cursor/hooks/on-error.py
cat logs/errors.jsonl
```

**Confirm exit code is correct** — exit code `2` blocks the action, `0` allows:

```bash
echo '{}' | python .cursor/hooks/pre-send.py; echo "exit: $?"
# gate hooks should exit 0 (let Cursor read the permission field from stdout)
```

---

## Step 5 — Enable: save `hooks.json`, confirm Cursor reloads

1. Save `.cursor/hooks.json` — Cursor watches this file and reloads automatically.
2. Open Cursor Settings → **Hooks** tab to confirm your hook appears in the list.
3. Trigger the event once (e.g. ask the agent to create a calendar event) and watch the confirmation dialog appear.
4. If the hook does not appear, check: Settings → **Hooks output channel** for script errors.

---

## Checklist

- [ ] Correct event chosen from the table in Step 1
- [ ] New entry added to the right array in `.cursor/hooks.json`
- [ ] `"command"` path starts with `.cursor/hooks/` (not `./hooks/`)
- [ ] `"failClosed": true` set for any gate hook; omitted or `false` for audit hooks
- [ ] Script reads from `sys.stdin` and prints one JSON object to `sys.stdout`
- [ ] Gate hooks return `"permission": "allow" | "ask" | "deny"` in the JSON output
- [ ] Audit hooks return `{}` or `{"additional_context": "..."}` — never `"permission"`
- [ ] `tool_input` parsed with `json.loads()` — it arrives as a string, not a dict
- [ ] Log files written under `logs/` with `.jsonl` extension and one JSON object per line
- [ ] Manual stdin test passes — correct output printed, correct exit code (0)
- [ ] Audit log file exists and contains one entry after the manual test
- [ ] Hook visible in Cursor Settings → Hooks tab after saving `hooks.json`
- [ ] Live trigger test confirms the Cursor dialog / audit entry appears correctly
