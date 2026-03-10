# SRS Must + Should Traceability Checklist

This checklist maps SRS requirements to implementation artifacts and verification evidence.

## Orchestrator (OA)


| ID                                   | Status      | Implementation Evidence                                                                              | Verification                                  |
| ------------------------------------ | ----------- | ---------------------------------------------------------------------------------------------------- | --------------------------------------------- |
| OA-01 EN/AR input                    | Implemented | `routers/chat.py`, `src/components/chat/MessageBubble.tsx`                                           | UI and API support `language` + RTL rendering |
| OA-02 Decompose intent to task graph | Implemented | `agents/orchestrator.py` (`decompose_node`)                                                          | `python -c ...run_async(...)` smoke test      |
| OA-03 Route to correct subagent      | Implemented | `agents/orchestrator.py` `_get_subagent` registry                                                    | Calendar flow + subagent smoke logs           |
| OA-04 Aggregate results              | Implemented | `agents/orchestrator.py` `aggregate_node`                                                            | Chat response includes aggregated content     |
| OA-05 Session context                | Implemented | `db/session_repo.py` (`message` storage), `routers/chat.py` history pass-through                     | `GET /sessions/{id}` returns messages         |
| OA-06 Plan mode                      | Implemented | `agents/orchestrator.py` `route_after_decompose`, `src/components/plan/PlanModePreview.tsx`          | `plan_mode=true` chat path returns task graph |
| OA-07 Graceful partial failure       | Implemented | `agents/orchestrator.py` `_run_one`, `dispatch_node`                                                 | Failed nodes represented in summary           |
| OA-08 Tool-call budget (Should)      | Implemented | `agents/orchestrator.py` `DEFAULT_TOOL_CALL_BUDGET`, `dispatch_node` + `hooks/on_budget_exceeded.py` | Budget-exceeded branch returns partials       |
| OA-09 Streaming (Should)             | Implemented | `routers/chat.py` NDJSON stream, `src/services/chatApi.ts` `onDelta`                                 | Frontend progressive content updates          |


## Subagents


| Area                      | Status      | Evidence                                                                                 |
| ------------------------- | ----------- | ---------------------------------------------------------------------------------------- |
| Calendar CA-01..CA-05     | Implemented | `agents/calendar_agent.py`, `agents/calendar_client.py`                                  |
| Email EA-01..EA-05        | Implemented | `agents/email_agent.py`, `agents/gmail_client.py`, `hooks/gate/pre_send.py`              |
| Notion NA-01..NA-05       | Implemented | `agents/notion_agent.py`, `agents/notion_client.py`                                      |
| GitHub GA-01..GA-04       | Implemented | `agents/github_agent.py`, `agents/github_client.py`                                      |
| Web Research WA-01..WA-04 | Implemented | `agents/web_research_agent.py`, `agents/web_research_client.py`, `prompts/research.yaml` |


## Hook System (HK)


| ID                                | Status      | Evidence                                                            |
| --------------------------------- | ----------- | ------------------------------------------------------------------- |
| HK-01 pre-send                    | Implemented | `hooks/gate/pre_send.py`                                            |
| HK-02 pre-write                   | Implemented | `hooks/gate/pre_write.py`                                           |
| HK-03 post-action                 | Implemented | `hooks/post_action.py`, `agents/base.py` integration                |
| HK-04 on-error                    | Implemented | `hooks/on_error.py`, `agents/base.py` integration                   |
| HK-05 on-budget-exceeded (Should) | Implemented | `hooks/on_budget_exceeded.py`, `agents/orchestrator.py` integration |
| HK-06 on-auth-failure             | Implemented | `hooks/on_auth_failure.py`, `auth/dependencies.py` integration      |


## API + Data Model


| Requirement                 | Status      | Evidence                                                                               |
| --------------------------- | ----------- | -------------------------------------------------------------------------------------- |
| Chat endpoint contract      | Implemented | `routers/chat.py`, `schemas/chat.py`                                                   |
| Session endpoints           | Implemented | `routers/sessions.py`, `schemas/session.py`                                            |
| Error contract (SRS 6.3)    | Implemented | `core/errors.py`, `main.py` exception handlers                                         |
| Session + Audit persistence | Implemented | `config/database.py`, `db/session_repo.py`                                             |
| Message history persistence | Implemented | `config/database.py` (`message`), `db/session_repo.py` (`create_message/get_messages`) |
| Audit retention (30d)       | Implemented | `db/session_repo.py` (`prune_old_audit_entries`), `main.py` lifespan call              |


## Frontend UX (Must + Should)


| Requirement                        | Status      | Evidence                                                                           |
| ---------------------------------- | ----------- | ---------------------------------------------------------------------------------- |
| NFR-U1 Arabic RTL                  | Implemented | `src/components/chat/MessageBubble.tsx`, `ChatWindow.tsx` input direction          |
| NFR-U2 Human-readable errors       | Implemented | `src/components/ui/ErrorBanner.tsx`                                                |
| NFR-U3 Plan read/write distinction | Implemented | `src/components/plan/PlanModePreview.tsx` with `op_type` badges                    |
| Progressive streaming UX           | Implemented | `src/services/chatApi.ts` + `src/components/chat/ChatWindow.tsx` placeholder merge |


## Verification Log

- Backend DB init: `python -c "from config.database import init_db; init_db(); print('db ok')"` -> success.
- Orchestrator smoke: `run_async(...)` -> task graph + summary + subagent results returned.
- API integration smoke (`TestClient`):
  - `POST /api/v1/sessions` -> success
  - `POST /api/v1/chat` -> 200
  - `GET /api/v1/sessions/{id}` -> includes `messages`
  - `GET /api/v1/sessions/{id}/audit` -> 200
- Frontend build: `cd frontend && npm run build` -> success.

