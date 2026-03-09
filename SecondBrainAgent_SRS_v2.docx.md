

**SOFTWARE REQUIREMENTS SPECIFICATION**

**Second Brain Agent**

Personal AI Chief of Staff — Multi-MCP Agentic System

| Field | Value |
| :---- | :---- |
| Document Version | v2.0 |
| Status | Draft — Under Review |
| Author | Yaz |
| Reviewer | — |
| Date | March 2026 |
| Project Type | Personal / Portfolio |
| Target Platform | Web (React \+ FastAPI) / CLI |
| Classification | Confidential — Internal Use Only |

**Table of Contents**

# **1\. Introduction**

## **1.1 Purpose**

This document defines the software requirements for the Second Brain Agent — a personal AI chief of staff that orchestrates multiple external services through a unified natural language interface. It serves as both a portfolio project showcasing advanced agentic AI engineering and a production-grade personal productivity system.

This SRS is the single source of truth for what the system will and will not do. Any feature not described here is out of scope for v1.

## **1.2 Scope**

The Second Brain Agent accepts natural language commands from a single authenticated user and autonomously delegates tasks across multiple connected services via MCP (Model Context Protocol) servers. The system replaces fragmented manual workflows across calendar, email, notes, code tracking, and research into one conversational interface.

### **In Scope**

* Multi-MCP orchestration across 5 service domains

* Single-user authentication and session management

* Pre/post action hook system for safety and audit

* Plan Mode: show execution plan before acting on write operations

* Arabic and English natural language input

### **Out of Scope (v1)**

* Multi-user or team accounts

* Mobile native application (iOS / Android)

* Voice input / output

* Custom LLM fine-tuning

* Integration with services beyond the 5 defined MCP domains

* Billing or subscription management

## **1.3 Document Conventions**

| Term | Definition |
| :---- | :---- |
| SHALL | Mandatory requirement — must be implemented for system acceptance |
| SHOULD | Recommended requirement — strong preference, may be deferred |
| MAY | Optional enhancement — implement if time allows |
| Agent | Autonomous LLM-powered system capable of reasoning and multi-step tool use |
| MCP | Model Context Protocol — standardized server interface for LLM tool calls |
| Subagent | Specialized agent delegated a subtask by the Orchestrator |
| Hook | Event-triggered callback that fires before or after an agent action |
| Orchestrator | Central agent that receives user intent and routes to subagents |
| Tool Call | Structured function invocation dispatched to an MCP server |
| Task Graph | Directed acyclic graph of subtasks produced by the Orchestrator |
| Plan Mode | Dry-run mode: Orchestrator shows its task graph before executing |

## **1.4 Intended Audience**

| Audience | Purpose |
| :---- | :---- |
| Developer (Yaz) | Primary builder and maintainer — implementation reference |
| Interviewers / Recruiters | Agentic AI engineering competency review |
| Cursor Ambassador Program | Showcase of advanced Cursor \+ MCP workflows |
| Lucidya Team | Reference architecture for potential internal adoption |

## **1.5 Assumptions and Dependencies**

| ID | Assumption / Dependency | Risk if False |
| :---- | :---- | :---- |
| A-01 | User has active accounts on Google, GitHub, and Notion | Integration fails at auth layer |
| A-02 | Cursor IDE is used as the primary development environment | Cursor showcase value lost |
| A-03 | claude-sonnet-4-20250514 is used as the base LLM | Tool call behavior may differ |
| A-04 | MCP servers are accessible via official provider endpoints | Custom hosting required |
| A-05 | System is single-user — no multi-tenancy required in v1 | Auth model must be redesigned |
| A-06 | User has a stable internet connection during agent execution | Timeouts and partial failures |

## **1.6 Revision History**

| Version | Date | Author | Summary |
| :---- | :---- | :---- | :---- |
| v1.0 | March 2026 | Yaz | Initial draft |
| v2.0 | March 2026 | Yaz | Added TOC, acceptance criteria, data model, API spec, out-of-scope, resolved NFR conflicts |

# **2\. System Overview**

## **2.1 Product Description**

The Second Brain Agent is a conversational productivity system. The user submits one natural language request — for example: 'plan my week, clear my inbox, and update my Notion goals' — and the system decomposes that intent, selects the right MCP-connected services, executes multi-step workflows, and returns a unified summary.

The architecture follows a hierarchical agentic pattern: an Orchestrator Agent receives user intent, constructs a task graph of required operations, and dispatches independent subtasks to specialized Subagents in parallel. Sequential tasks are chained. Each Subagent owns exactly one MCP domain and returns structured results back to the Orchestrator for aggregation.

## **2.2 Key Differentiators**

* Multi-MCP orchestration — coordinated cross-service automation, not a single-tool wrapper

* Hook system — pre/post action callbacks for logging, confirmation gates, and error recovery

* Built entirely in Cursor — live demonstration of MCPs, Plan Mode, Subagents, Hooks, and Skills

* Arabic-first — prompt layer natively supports Arabic input and output

* Observable by design — all write actions produce a structured audit trail

## **2.3 System Layers**

| Layer | Component | Technology | Responsibility |
| :---- | :---- | :---- | :---- |
| Presentation | Chat UI / CLI | React 19 \+ Vite / Terminal | Render input/output, display Plan Mode previews |
| Orchestration | Orchestrator Agent | Claude API \+ LangGraph | Intent classification, task graph, subagent dispatch |
| Agent Layer | 5 Domain Subagents | MCP Protocol \+ Claude API | Execute tool calls within one service domain |
| Integration | External Services | Gmail, GCal, Notion, GitHub, Web | Source of truth for each data domain |
| Safety | Hook System | Python callbacks / Webhooks | Confirm writes, log actions, handle errors |
| Persistence | Database | SQLite / Supabase | Session state, audit log, user preferences |
| Auth | Identity Layer | JWT \+ OAuth2 per service | User session and per-service credential isolation |
| Observability | Logging | Structured JSON | Trace every tool call, duration, result, and error |

*Note: A formal architecture diagram (C4 or sequence diagram) should be produced separately as a Mermaid/draw.io artifact linked from this document.*

## **2.4 Data Flow Summary**

A single user request passes through the following stages before a response is returned:

1. User submits natural language message (English or Arabic)

2. Orchestrator classifies intent and constructs a directed task graph

3. Pre-action hooks fire on any planned write operations requiring confirmation

4. Independent subtasks are dispatched to subagents in parallel

5. Dependent subtasks execute sequentially after their dependencies resolve

6. Each subagent invokes tool calls via its MCP server and returns a structured result

7. Post-action hooks log all completed write operations to the audit trail

8. Orchestrator aggregates all results and generates a user-facing natural language summary

# **3\. Functional Requirements**

*Priority levels: Must Have \= required for v1 launch, Should Have \= strong preference for v1, May Have \= v2 candidate.*

## **3.1 Orchestrator Agent (OA)**

| ID | Requirement | Priority | Acceptance Criteria |
| :---- | :---- | :---- | :---- |
| OA-01 | SHALL accept natural language input in English and Arabic | Must Have | System correctly processes test prompts in both languages without falling back to English |
| OA-02 | SHALL decompose user intent into a task graph of subtasks | Must Have | Given a multi-intent prompt, the agent produces a task graph with at least 2 correctly identified subtasks |
| OA-03 | SHALL select and invoke the correct subagent per subtask | Must Have | Calendar tasks route to CA, email tasks to EA, etc. — verified by integration test suite |
| OA-04 | SHALL aggregate subagent results into a single response | Must Have | Output is a coherent natural language summary referencing results from all invoked subagents |
| OA-05 | SHALL maintain conversation context within a session | Must Have | Follow-up messages correctly reference prior turns without repeating the full prompt |
| OA-06 | SHALL support Plan Mode — display task graph before acting | Must Have | User can see all planned tool calls and cancel before any write operation is executed |
| OA-07 | SHALL degrade gracefully when a subagent fails | Must Have | Partial results from working subagents are returned with a clear per-agent error notice |
| OA-08 | SHALL enforce a maximum tool call budget per request | Should Have | Requests exceeding the budget are halted with a summary of partial results and a budget-exceeded notice |
| OA-09 | SHOULD support streaming responses to the UI | Should Have | First token appears within 3 seconds of request submission |
| OA-10 | MAY support multi-session history retrieval | May Have | User can reference outputs from a previous session by session ID |

## **3.2 Subagent: Calendar Agent (CA)**

| ID | Requirement | Priority | Acceptance Criteria |
| :---- | :---- | :---- | :---- |
| CA-01 | SHALL read events for a specified date range | Must Have | Returns all events between start and end date in structured JSON |
| CA-02 | SHALL create calendar events with title, time, and attendees | Must Have | Event appears in Google Calendar within 5 seconds of creation |
| CA-03 | SHALL update and delete existing events | Must Have | Modified/deleted events reflect in Google Calendar, confirmed via re-fetch |
| CA-04 | SHALL find free time slots given a duration and time window | Must Have | Returns at least one available slot, or explicitly states none found |
| CA-05 | SHALL detect and surface scheduling conflicts to Orchestrator | Should Have | Returns a conflict list when overlapping events are detected in the requested window |

## **3.3 Subagent: Email Agent (EA)**

| ID | Requirement | Priority | Acceptance Criteria |
| :---- | :---- | :---- | :---- |
| EA-01 | SHALL retrieve and summarize inbox by filter (unread, sender, date) | Must Have | Returns a structured list of email summaries matching the filter |
| EA-02 | SHALL draft email replies based on Orchestrator-provided context | Must Have | Draft is grammatically correct, contextually relevant, and stored in Drafts folder |
| EA-03 | SHALL send emails only after explicit user confirmation | Must Have | No email is sent without a pre-send hook confirmation step — verified by unit test |
| EA-04 | SHALL label or archive emails based on specified rules | Should Have | Target emails are correctly labeled/archived in Gmail |
| EA-05 | SHALL never expose raw email credentials to the Orchestrator | Must Have | All Gmail access goes through the MCP server — credentials are never passed in prompt context |

## **3.4 Subagent: Notion Agent (NA)**

| ID | Requirement | Priority | Acceptance Criteria |
| :---- | :---- | :---- | :---- |
| NA-01 | SHALL read from the user's Notion Second Brain workspace | Must Have | Returns correctly parsed page content and database rows |
| NA-02 | SHALL create new pages and database entries | Must Have | New page appears in Notion within 5 seconds |
| NA-03 | SHALL update existing pages and append to databases | Must Have | Updated content is reflected in Notion on re-fetch |
| NA-04 | SHALL search Notion by keyword and return ranked results | Should Have | Returns top 5 relevant pages for a given keyword |
| NA-05 | SHALL sync weekly goals and log daily accomplishments | Should Have | Accomplishment entries are appended to the correct database with timestamp |

## **3.5 Subagent: GitHub Agent (GA)**

| ID | Requirement | Priority | Acceptance Criteria |
| :---- | :---- | :---- | :---- |
| GA-01 | SHALL fetch recent commit activity across specified repositories | Must Have | Returns commits with message, timestamp, and repo for the specified period |
| GA-02 | SHALL summarize open pull requests and issues | Should Have | Returns a list of open PRs/issues with title, status, and author |
| GA-03 | SHALL generate a developer activity report (daily or weekly) | Should Have | Report contains commit count, lines changed, and active repos for the period |
| GA-04 | SHALL read repository structure for documentation support | May Have | Returns directory tree and key file list for a specified repository |

## **3.6 Subagent: Web Research Agent (WA)**

| ID | Requirement | Priority | Acceptance Criteria |
| :---- | :---- | :---- | :---- |
| WA-01 | SHALL execute web search and return summarized results | Must Have | Returns at least 3 relevant results with title, URL, and a paraphrased summary |
| WA-02 | SHALL fetch and parse a specific URL when provided | Should Have | Returns main content of the page in clean plain text |
| WA-03 | SHALL cite all sources in structured format | Must Have | Every fact returned includes a source URL and publication date where available |
| WA-04 | SHALL never reproduce more than 15 words verbatim from a source | Must Have | Output passes a content reproduction check — no direct long quotes |

## **3.7 Hook System**

| Hook ID | Hook Name | Trigger | Action | Priority |
| :---- | :---- | :---- | :---- | :---- |
| HK-01 | pre-send | Before any email send | Block send, surface confirmation dialog to user | Must Have |
| HK-02 | pre-write | Before any Notion / GCal write | Log planned diff to audit trail before applying | Must Have |
| HK-03 | post-action | After any completed tool call | Append structured entry to session audit log | Must Have |
| HK-04 | on-error | On any subagent tool call error | Log error, notify user inline, continue other agents | Must Have |
| HK-05 | on-budget-exceeded | Tool call budget limit reached | Halt execution, return partial results with notice | Should Have |
| HK-06 | on-auth-failure | OAuth / token error on MCP call | Prompt user to re-authenticate, do not silently fail | Must Have |

# **4\. Non-Functional Requirements**

## **4.1 Performance**

| ID | Requirement | Target | Measurement Method |
| :---- | :---- | :---- | :---- |
| NFR-P1 | Time to first streamed token for single-agent tasks | \< 8 seconds | Measured from request submission to first token received at the UI |
| NFR-P2 | Total response time for multi-agent tasks (3+ subagents) | \< 45 seconds | End-to-end timing from request to final aggregated response |
| NFR-P3 | System handles multiple browser tabs for the same user | No state bleed between tabs | Integration test: two tabs submit concurrent requests, results are correctly isolated |

*Rationale: NFR-P1 was revised from 5s to 8s. Claude API cold start alone averages 2-4s, and including MCP round-trip latency, 5s is not achievable in practice for a streaming first token. NFR-P3 replaces the previous 'concurrent sessions' requirement which conflicted with the single-user scope defined in Section 8\.*

## **4.2 Security**

| ID | Requirement | Priority |
| :---- | :---- | :---- |
| NFR-S1 | All MCP credentials SHALL be stored in environment variables — never in source code or prompts | Must Have |
| NFR-S2 | OAuth2 tokens SHALL be refreshed automatically and revokable via a settings command | Must Have |
| NFR-S3 | User sessions SHALL be authenticated via JWT with a 24-hour expiry and refresh token support | Must Have |
| NFR-S4 | All write actions SHALL be logged to an audit trail retained for a minimum of 30 days | Must Have |
| NFR-S5 | Write operations (email send, calendar create/delete) SHALL require hook confirmation | Must Have |
| NFR-S6 | The system SHALL not log or persist raw email body content beyond the active session | Should Have |

## **4.3 Reliability**

| ID | Requirement | Priority |
| :---- | :---- | :---- |
| NFR-R1 | Subagent failures SHALL NOT propagate — remaining subagents complete and partial results are returned | Must Have |
| NFR-R2 | Failed tool calls SHALL be retried once with a 3-second exponential backoff before failing | Should Have |
| NFR-R3 | Partial results SHALL always be surfaced to the user with a clear per-subagent status indicator | Must Have |
| NFR-R4 | The system SHALL recover from an LLM timeout by returning a structured error message, not a crash | Must Have |

## **4.4 Maintainability**

| ID | Requirement | Priority |
| :---- | :---- | :---- |
| NFR-M1 | Each subagent SHALL be independently deployable and independently unit-testable | Must Have |
| NFR-M2 | Adding a new MCP domain SHALL require no changes to the Orchestrator core logic | Must Have |
| NFR-M3 | All agent system prompts SHALL be externalized to YAML config files — not hardcoded | Must Have |
| NFR-M4 | Prompt versions SHALL be tracked in git alongside the codebase | Should Have |

## **4.5 Usability**

| ID | Requirement | Priority |
| :---- | :---- | :---- |
| NFR-U1 | The system SHALL support Arabic RTL layout in the Chat UI | Must Have |
| NFR-U2 | Error messages SHALL be human-readable — no raw stack traces exposed to the user | Must Have |
| NFR-U3 | Plan Mode output SHALL clearly distinguish between read (safe) and write (destructive) ops | Must Have |
| NFR-U4 | The system SHALL provide an activity log view accessible from the UI | Should Have |

# **5\. Data Model**

## **5.1 Core Entities**

| Entity | Key Fields | Storage | Notes |
| :---- | :---- | :---- | :---- |
| Session | session\_id, user\_id, created\_at, last\_active, status | SQLite / Supabase | One session per browser tab. Status: active | expired | closed |
| Message | message\_id, session\_id, role, content, language, timestamp | SQLite / Supabase | Role: user | assistant. Language: en | ar |
| TaskGraph | graph\_id, session\_id, intent\_raw, nodes\[\], edges\[\], status | In-memory (session lifetime) | Serialized to JSON for Plan Mode display |
| TaskNode | node\_id, subagent, tool\_call, status, result, error, duration\_ms | In-memory \+ audit log | Status: pending | running | done | failed |
| AuditEntry | entry\_id, session\_id, hook\_id, node\_id, action, timestamp, diff | SQLite / Supabase | Retained 30 days per NFR-S4 |
| OAuthToken | service, access\_token, refresh\_token, expires\_at, scope | Encrypted env / secrets manager | Never stored in DB |
| UserPreference | key, value, updated\_at | SQLite / Supabase | Language preference, tool call budget, Plan Mode default |

## **5.2 Audit Log Schema**

Every write action produces one AuditEntry record with the following structure:

| Field | Type | Description |
| :---- | :---- | :---- |
| entry\_id | UUID | Globally unique identifier for the audit entry |
| session\_id | UUID | Reference to the originating session |
| hook\_id | String | Hook that generated this entry (e.g., pre-write, post-action) |
| node\_id | UUID | Reference to the TaskNode that triggered this entry |
| action | String | Human-readable description of the write operation performed |
| timestamp | ISO 8601 | UTC timestamp of when the action was completed |
| diff | JSON | Before/after snapshot of the affected resource (where applicable) |
| status | Enum | success | failed | cancelled |

# **6\. API Specification**

## **6.1 Chat Endpoint**

| Field | Value |
| :---- | :---- |
| Method | POST |
| Path | /api/v1/chat |
| Auth | Bearer JWT (Authorization header) |
| Description | Submit a user message to the Orchestrator Agent and receive a response |

### **Request Body**

| Field | Type | Required | Description |
| :---- | :---- | :---- | :---- |
| session\_id | string (UUID) | Yes | Active session identifier |
| message | string | Yes | User natural language message (max 4,096 chars) |
| language | enum: en | ar | No | Override language detection — default: auto |
| plan\_mode | boolean | No | If true, return task graph only — do not execute. Default: false |
| stream | boolean | No | Enable token streaming. Default: true |

### **Response Body**

| Field | Type | Description |
| :---- | :---- | :---- |
| session\_id | string | Echo of the session identifier |
| message\_id | string (UUID) | Unique ID of this assistant message |
| content | string | Final aggregated natural language response |
| task\_graph | object | null | Populated when plan\_mode is true — contains nodes and edges |
| subagent\_results | array | Per-subagent status and summary (id, status, summary) |
| audit\_entries | array | List of audit entry IDs generated during this request |
| error | object | null | Error details if the overall request failed |

## **6.2 Session Endpoints**

| Method | Path | Description |
| :---- | :---- | :---- |
| POST | /api/v1/sessions | Create a new session — returns session\_id and JWT |
| GET | /api/v1/sessions/:id | Get session metadata and message history |
| DELETE | /api/v1/sessions/:id | Close and expire a session |
| GET | /api/v1/sessions/:id/audit | Retrieve the audit log for a session |

## **6.3 Error Response Contract**

All errors return a consistent JSON structure:

| Field | Type | Description |
| :---- | :---- | :---- |
| error\_code | string | Machine-readable code: auth\_failure | rate\_limit | not\_found | timeout | budget\_exceeded | internal\_error |
| error\_message | string | Human-readable explanation safe to display in the UI |
| subagent | string | null | Name of the subagent that failed (if applicable) |
| retryable | boolean | Whether the client should offer a retry option to the user |

# **7\. MCP Integration Specification**

## **7.1 MCP Server Registry**

| Subagent | MCP Server | Auth Method | Rate Limit | Status |
| :---- | :---- | :---- | :---- | :---- |
| Calendar Agent | Google Calendar MCP | OAuth2 | 600 req/min | Available |
| Email Agent | Gmail MCP | OAuth2 | 250 units/user/sec | Available |
| Notion Agent | Notion MCP | Integration Token | 3 req/sec | Available |
| GitHub Agent | GitHub MCP | PAT / OAuth2 | 5,000 req/hr | Available |
| Web Research Agent | Web Search (built-in) | API Key | Provider-dependent | Available |

## **7.2 Tool Call Contract**

All subagents must conform to the following contract when invoking MCP tool calls:

| Contract Field | Specification |
| :---- | :---- |
| Input format | Structured JSON — intent string, parameters object, and constraints object |
| Output format | Structured JSON — result object, metadata object, status code (200 / 4xx / 5xx) |
| Error types | auth\_failure | rate\_limit | not\_found | timeout | permission\_denied |
| Timeout | All tool calls must resolve or emit a timeout error within 10 seconds |
| Retry policy | On timeout or 5xx: retry once after 3 seconds. On 4xx: do not retry, surface error |
| Credential scope | Credentials must never appear in tool call inputs or LLM prompt context |

## **7.3 Cursor Feature Mapping**

This project serves as a Cursor Ambassador showcase. The following table maps every advanced Cursor feature to its concrete implementation in this project:

| Cursor Feature | Implementation | Location in Project |
| :---- | :---- | :---- |
| MCP Servers | Each subagent's MCP server registered in .cursor/mcp.json | .cursor/mcp.json |
| Plan Mode | Orchestrator dry-run preview maps to Cursor's agent plan view | Orchestrator system prompt \+ UI toggle |
| Subagents | Each domain agent is a Cursor subagent task with its own context | agents/ directory |
| Hooks | Pre/post hooks implemented as Cursor Hooks \+ Python callbacks | hooks/ directory |
| Skills | Reusable prompt templates per domain stored as Cursor Skills | .cursor/skills/ |
| @Docs | LangGraph, MCP SDK, and Anthropic API docs indexed for context | Cursor Docs settings |
| Background Agent | Long-running research tasks delegated to Cursor Background Agent | WA subagent config |

# **8\. System Architecture**

## **8.1 Tech Stack**

| Layer | Technology | Version | Rationale |
| :---- | :---- | :---- | :---- |
| LLM Backend | Claude API (Anthropic) | claude-sonnet-4-20250514 | Best-in-class tool use, Arabic support, and long context |
| Agent Framework | LangGraph | Latest stable | First-class multi-agent graph support with checkpointing |
| Backend API | FastAPI (Python) | 0.115+ | Async, minimal overhead, native Pydantic for request validation |
| Frontend | React 19 \+ Vite \+ Tailwind | React 19 | Modern, performant, and familiar stack |
| MCP Protocol | Anthropic MCP SDK | Latest stable | Standard interface — adding new services requires no core changes |
| Database | SQLite (dev) / Supabase (prod) | — | Audit log, session state, preferences — no heavy infra for v1 |
| Auth | JWT \+ OAuth2 per service | — | Isolated credentials per service — revokable independently |
| Observability | Structured JSON logging | — | Machine-parseable logs compatible with any log aggregator |

## **8.2 Agent Communication Flow**

Detailed request lifecycle for a multi-intent command:

9. User submits natural language message via Chat UI or CLI

10. FastAPI receives the request, validates JWT, resolves session

11. Orchestrator Agent is invoked with full session message history as context

12. Orchestrator classifies intent and constructs a TaskGraph (nodes \+ edges)

13. If plan\_mode is true: TaskGraph is serialized and returned — no execution

14. Pre-action hooks fire for all planned write operations (user confirmation required)

15. Independent TaskNodes are dispatched to their subagents in parallel

16. Dependent TaskNodes execute sequentially after their predecessor nodes resolve

17. Each subagent invokes tool calls against its MCP server with a 10-second timeout

18. post-action hook fires after each completed tool call — writes to audit log

19. Orchestrator receives all NodeResults, aggregates into a final natural language response

20. FastAPI streams or returns the final response to the UI

## **8.3 Deployment Architecture (v1 — Local)**

| Component | v1 (Local Dev) | v2 Target (Cloud) |
| :---- | :---- | :---- |
| Backend API | uvicorn localhost:8000 | Railway / Fly.io |
| Frontend | Vite dev server :5173 | Vercel |
| Database | SQLite file | Supabase Postgres |
| MCP Servers | Cursor local MCP config | Hosted MCP endpoints (per provider) |
| Auth | Dev JWT secret in .env | Auth0 / Supabase Auth |
| Secrets | .env file | Railway / Vercel environment secrets |

# **9\. User Stories**

| ID | Story | Acceptance Criteria | Linked Reqs |
| :---- | :---- | :---- | :---- |
| US-01 | As a user, I want to send one message to plan my week so that I don't need to open multiple apps | Agent reads calendar, identifies free slots, and returns a proposed weekly plan without any app switching | CA-01, CA-03, CA-04, OA-02 |
| US-02 | As a user, I want a summary of my unread emails with draft replies ready | Agent returns a list of unread emails with a draft reply for each that has a clear action item | EA-01, EA-02, EA-03 |
| US-03 | As a user, I want to update my Notion goals based on what I shipped this week | Agent reads GitHub commits, compares to existing Notion goals, and proposes an update for confirmation | GA-01, NA-03, NA-05, HK-02 |
| US-04 | As a user, I want a GitHub activity report for the week | Report includes commit count, PRs, issues, and top repos — formatted as a readable summary | GA-01, GA-02, GA-03 |
| US-05 | As a user, I want to research a topic and get a summarized brief | Returns a structured brief with at least 3 cited sources, no verbatim reproduction \> 15 words | WA-01, WA-03, WA-04 |
| US-06 | As a user, I want to review the agent's plan before it executes | Plan Mode shows all planned tool calls with read vs. write distinction before any action is taken | OA-06, HK-02, NFR-U3 |
| US-07 | As a user, I want to interact in Arabic and receive an Arabic response | System correctly processes Arabic input and returns a response in Arabic without language degradation | OA-01, NFR-U1 |

# **10\. Constraints**

## **10.1 Technical Constraints**

| ID | Constraint | Impact |
| :---- | :---- | :---- |
| TC-01 | claude-sonnet-4-20250514 context window is 200k tokens | Long conversation histories must be summarized or truncated to stay within budget |
| TC-02 | Gmail MCP rate limit: 250 quota units per user per second | Bulk inbox operations must be batched — no fire-and-forget loops |
| TC-03 | GitHub API: 5,000 requests per hour for authenticated users | High-frequency polling is not supported — activity reports use single scoped queries |
| TC-04 | Notion API rate limit: 3 requests per second | Notion subagent must queue writes and avoid parallel database mutations |
| TC-05 | System is single-user — no multi-tenancy in v1 | Auth model, database schema, and session management are not designed for shared use |

## **10.2 Business Constraints**

| ID | Constraint |
| :---- | :---- |
| BC-01 | The project must be buildable end-to-end inside Cursor IDE to serve the Ambassador showcase narrative |
| BC-02 | All core components must use open source libraries or free-tier services |
| BC-03 | No user data or conversation content may be sent to third-party analytics services |
| BC-04 | The project must be completable by a single developer within the internship timeline |

# **11\. Open Questions**

| ID | Question | Owner | Target Date | Status |
| :---- | :---- | :---- | :---- | :---- |
| Q-01 | Should subagents stream tokens or return full batch responses? | Yaz | Week 1 | Open |
| Q-02 | Persist conversation history in SQLite or in-memory only for v1? | Yaz | Week 1 | Open |
| Q-03 | Should Plan Mode be always-on or opt-in per request? | Yaz | Week 2 | Open |
| Q-04 | Which Notion database schema to adopt for the Second Brain? | Yaz | Week 2 | Open |
| Q-05 | Deploy backend to Railway or Fly.io for v1 cloud target? | Yaz | Week 3 | Open |
| Q-06 | Should the UI support dark mode given the Thmanyah-inspired minimal palette? | Yaz | Week 2 | Open |
| Q-07 | What is the maximum tool call budget per request (default value)? | Yaz | Week 1 | Open |

End of Document — Second Brain Agent SRS v2.0