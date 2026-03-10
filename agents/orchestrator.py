"""
Orchestrator Agent — SRS §3.1 (OA-02, OA-03, OA-06).
Decomposes intent into a task graph, dispatches to subagents, supports Plan Mode.
Uses LangGraph for flow: decompose -> (plan_mode? return graph : dispatch -> aggregate).
"""
from __future__ import annotations

import asyncio
import json
import os
import uuid
from datetime import datetime, timedelta
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from agents.base import HookContext, NodeResult, TaskNode
from agents.calendar_agent import CalendarAgent
from agents.email_agent import EmailAgent
from agents.notion_agent import NotionAgent
from agents.github_agent import GitHubAgent
from hooks.on_budget_exceeded import on_budget_exceeded
try:
    from agents.web_research_agent import WebResearchAgent
except Exception:
    WebResearchAgent = None

# ---------------------------------------------------------------------------
# OA-02 Task graph state (SRS §5.1 TaskGraph, TaskNode)
# ---------------------------------------------------------------------------


class OrchestratorState(TypedDict, total=False):
    intent_raw: str
    history: list[dict[str, Any]]
    plan_mode: bool
    session_id: str
    nodes: list[dict[str, Any]]
    edges: list[dict[str, str]]
    results: dict[str, dict[str, Any]]
    budget_exceeded: bool
    budget_message: str
    summary: str


def _make_task_graph_serial(state: OrchestratorState) -> dict:
    """Serializable task graph for Plan Mode (OA-06) and API response."""
    nodes = state.get("nodes") or []
    edges = state.get("edges") or []
    return {
        "intent_raw": state.get("intent_raw", ""),
        "nodes": nodes,
        "edges": edges,
        "status": "planned" if state.get("plan_mode") else "executed",
    }


# ---------------------------------------------------------------------------
# OA-02 Decompose: intent -> task graph (subtasks with subagent + tool_call)
# ---------------------------------------------------------------------------

SUPPORTED_SUBAGENTS = {"calendar", "email", "notion", "github", "research"}
DEFAULT_TOOL_CALL_BUDGET = int(os.getenv("TOOL_CALL_BUDGET", "8"))
WRITE_VERBS = ("create", "update", "delete", "append", "send", "modify", "archive", "move")


def _infer_op_type(tool_call: str) -> str:
    action = tool_call.split(".", 1)[-1]
    return "write" if any(action.startswith(verb) for verb in WRITE_VERBS) else "read"


def _describe_tool_call(subagent: str, tool_call: str, params: dict[str, Any]) -> str:
    action = tool_call.split(".", 1)[-1].replace("_", " ")
    if subagent == "calendar" and tool_call == "calendar.list_events":
        return f"list events from {params.get('start_date')} to {params.get('end_date')}"
    if subagent == "email" and tool_call == "email.list_inbox":
        return f"list inbox emails ({params.get('q', params.get('filter', 'default filter'))})"
    if subagent == "notion" and tool_call == "notion.search":
        return f"search Notion for '{params.get('query', '')[:80]}'"
    if subagent == "github" and tool_call == "github.list_commits":
        return f"list commits for {params.get('owner', 'owner')}/{params.get('repo', 'repo')}"
    if subagent == "research":
        return f"{action}: {params.get('query', params.get('url', ''))}"
    return action


def _decompose_with_llm(intent: str, history: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """Use Claude to decompose intent into subtasks. Returns list of {subagent, tool_call, params}."""
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        return _decompose_fallback(intent)

    try:
        history_text = ""
        if history:
            lines = []
            for item in history[-8:]:
                role = item.get("role", "user")
                content = str(item.get("content", ""))[:300]
                lines.append(f"{role}: {content}")
            history_text = "\nRecent history:\n" + "\n".join(lines)
        prompt = f"""You are the planner for a personal assistant. Given the user message below, output a JSON array of subtasks. Each subtask must have: "subagent" (one of: calendar, email, notion, github, research), "tool_call" (e.g. calendar.list_events, email.list_inbox), "params" (object with required parameters for that tool). Keep 1-5 subtasks. Only use supported subagents.

User message: {intent}
{history_text}

Respond with ONLY a JSON array, no markdown or explanation. Example: [{{"subagent":"calendar","tool_call":"calendar.list_events","params":{{"start_date":"2025-03-10","end_date":"2025-03-16"}}}}]"""
        # Synchronous call for simplicity in a sync node; we run invoke in async context
        import anthropic as anthsync
        sync_client = anthsync.Anthropic(api_key=api_key)
        msg = sync_client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
        )
        text = msg.content[0].text if msg.content else "[]"
        # Strip markdown code block if present
        if "```" in text:
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        tasks = json.loads(text.strip())
        if not isinstance(tasks, list):
            return _decompose_fallback(intent)
        return [t for t in tasks if isinstance(t, dict) and t.get("subagent") in SUPPORTED_SUBAGENTS]
    except Exception:
        return _decompose_fallback(intent)


def _decompose_fallback(intent: str) -> list[dict[str, Any]]:
    """Rule-based fallback when no LLM: keyword -> one or two subtasks (OA-02: at least 2 for multi-intent)."""
    intent_lower = intent.lower()
    tasks = []
    # Use tomorrow when user says "tomorrow", else default week
    if "tomorrow" in intent_lower:
        t = (datetime.utcnow() + timedelta(days=1)).date()
        start_date = t.isoformat()
        end_date = (t + timedelta(days=1)).isoformat()
    else:
        start_date, end_date = "2025-03-10", "2025-03-16"
    if any(w in intent_lower for w in ("calendar", "event", "schedule", "week", "meeting", "slot", "tomorrow")):
        tasks.append({
            "subagent": "calendar",
            "tool_call": "calendar.list_events",
            "params": {"start_date": start_date, "end_date": end_date},
        })
    if any(w in intent_lower for w in ("email", "inbox", "mail")):
        tasks.append({
            "subagent": "email",
            "tool_call": "email.list_inbox",
            "params": {"q": "is:unread", "max_results": 10},
        })
    if any(w in intent_lower for w in ("notion", "note", "goal", "second brain")):
        tasks.append({
            "subagent": "notion",
            "tool_call": "notion.search",
            "params": {"query": intent[:100]},
        })
    if any(w in intent_lower for w in ("github", "commit", "pr", "repo")):
        tasks.append({
            "subagent": "github",
            "tool_call": "github.list_commits",
            "params": {"owner": "POGYaz", "repo": "AgentBrain", "per_page": 10},
        })
    if any(w in intent_lower for w in ("search", "research", "find", "look up")):
        tasks.append({
            "subagent": "research",
            "tool_call": "research.search_web",
            "params": {"query": intent[:200]},
        })
    if not tasks:
        tasks = [
            {"subagent": "calendar", "tool_call": "calendar.list_events", "params": {"start_date": "2025-03-10", "end_date": "2025-03-16"}},
            {"subagent": "research", "tool_call": "research.search_web", "params": {"query": intent[:200]}},
        ]
    return tasks


def decompose_node(state: OrchestratorState) -> dict[str, Any]:
    """OA-02: Decompose user intent into a task graph (nodes + edges)."""
    intent = state.get("intent_raw") or ""
    plan_mode = state.get("plan_mode", False)
    raw_tasks = _decompose_with_llm(intent, history=state.get("history"))
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, str]] = []
    for i, t in enumerate(raw_tasks):
        subagent = t.get("subagent", "research")
        tool_call = t.get("tool_call", "research.search_web")
        params = t.get("params") if isinstance(t.get("params"), dict) else {}
        node_id = str(uuid.uuid4())
        nodes.append({
            "node_id": node_id,
            "subagent": subagent,
            "tool_call": tool_call,
            "op_type": _infer_op_type(tool_call),
            "description": _describe_tool_call(subagent, tool_call, params),
            "status": "pending",
            "result": params,
            "error": None,
            "duration_ms": None,
        })
        if i == 0:
            edges.append({"source": "start", "target": node_id})
        else:
            edges.append({"source": nodes[i - 1]["node_id"], "target": node_id})
    return {
        "nodes": nodes,
        "edges": edges,
        "plan_mode": plan_mode,
    }


# ---------------------------------------------------------------------------
# OA-03 Dispatch: run each task node with the correct subagent (OA-07: isolate failures)
# ---------------------------------------------------------------------------

_REGISTRY: dict[str, Any] = {}


def _get_subagent(name: str) -> Any | None:
    if not _REGISTRY:
        _REGISTRY["calendar"] = CalendarAgent()
        _REGISTRY["email"] = EmailAgent()
        _REGISTRY["notion"] = NotionAgent()
        _REGISTRY["github"] = GitHubAgent()
        if WebResearchAgent is not None:
            _REGISTRY["research"] = WebResearchAgent()
    return _REGISTRY.get(name)


async def _run_one(
    session_id: str,
    node_dict: dict[str, Any],
) -> tuple[str, dict[str, Any]]:
    """Run a single task node; return (node_id, NodeResult as dict). OA-07: never raise."""
    node_id = node_dict["node_id"]
    subagent_name = node_dict.get("subagent", "")
    agent = _get_subagent(subagent_name)
    ctx = HookContext(session_id=session_id, node_id=node_id)
    params = dict(node_dict.get("result") or {})
    params.setdefault("session_id", session_id)
    node = TaskNode(
        node_id=node_dict["node_id"],
        subagent=node_dict["subagent"],
        tool_call=node_dict["tool_call"],
        status="pending",
        result=params,
    )
    if not agent:
        return node_id, NodeResult(
            node_id=node_id,
            subagent=subagent_name,
            status="failed",
            error="Subagent not implemented",
            duration_ms=0,
        ).model_dump()
    try:
        result = await agent.run(ctx, node)
        return node_id, result.model_dump()
    except Exception as e:
        return node_id, NodeResult(
            node_id=node_id,
            subagent=subagent_name,
            status="failed",
            error=str(e),
            duration_ms=0,
        ).model_dump()


async def _dispatch_all(session_id: str, nodes: list[dict]) -> list[tuple[str, dict]]:
    """Run all task nodes in parallel. OA-03, OA-07: parallel dispatch, isolate failures."""
    tasks = [_run_one(session_id, n) for n in nodes]
    return await asyncio.gather(*tasks)


async def dispatch_node(state: OrchestratorState) -> dict[str, Any]:
    """OA-03: Dispatch all nodes to correct subagent in parallel. Async for ainvoke."""
    session_id = state.get("session_id") or "default"
    nodes = state.get("nodes") or []
    if not nodes:
        return {"results": {}, "budget_exceeded": False, "budget_message": ""}
    budget = DEFAULT_TOOL_CALL_BUDGET
    within_budget = nodes[:budget]
    over_budget = nodes[budget:]
    pairs = await _dispatch_all(session_id, within_budget)
    results = {nid: res for nid, res in pairs}

    budget_exceeded = len(over_budget) > 0
    budget_message = ""
    if budget_exceeded:
        budget_message = (
            f"Tool-call budget exceeded: executed {len(within_budget)} of {len(nodes)} planned tasks. "
            "Returning partial results."
        )
        await on_budget_exceeded(session_id=session_id, message=budget_message)
        for node in over_budget:
            node_id = node["node_id"]
            results[node_id] = NodeResult(
                node_id=node_id,
                subagent=node.get("subagent", ""),
                status="failed",
                error="budget_exceeded",
                duration_ms=0,
                summary="Skipped due to tool-call budget limit.",
            ).model_dump()

    return {"results": results, "budget_exceeded": budget_exceeded, "budget_message": budget_message}


# ---------------------------------------------------------------------------
# OA-04 Aggregate: build summary from subagent results
# ---------------------------------------------------------------------------


def aggregate_node(state: OrchestratorState) -> dict[str, Any]:
    """OA-04: Coherent natural language summary from all NodeResults."""
    results = state.get("results") or {}
    parts = []
    for node_id, res in results.items():
        sub = res.get("subagent", "?")
        status = res.get("status", "?")
        summary = res.get("summary") or res.get("result")
        err = res.get("error")
        if status == "done" and summary:
            parts.append(f"[{sub}] {summary}")
        elif status == "failed":
            parts.append(f"[{sub}] Failed: {err or 'unknown'}")
        else:
            parts.append(f"[{sub}] {status}")
    if state.get("budget_exceeded"):
        parts.append(state.get("budget_message") or "Tool-call budget exceeded; partial results returned.")
    summary = "\n".join(parts) if parts else "No subagent results."
    return {"summary": summary}


# ---------------------------------------------------------------------------
# Plan Mode (OA-06): after decompose, return task graph only — no dispatch
# ---------------------------------------------------------------------------


def route_after_decompose(state: OrchestratorState) -> str:
    """If plan_mode, go to END; else go to dispatch."""
    return "end" if state.get("plan_mode") else "dispatch"


# ---------------------------------------------------------------------------
# LangGraph build and run
# ---------------------------------------------------------------------------


def build_orchestrator_graph():
    """Build the LangGraph: START -> decompose -> (end | dispatch -> aggregate -> END)."""
    graph = StateGraph(OrchestratorState)
    graph.add_node("decompose", decompose_node)
    graph.add_node("dispatch", dispatch_node)
    graph.add_node("aggregate", aggregate_node)
    graph.add_edge(START, "decompose")
    graph.add_conditional_edges("decompose", route_after_decompose, {"end": END, "dispatch": "dispatch"})
    graph.add_edge("dispatch", "aggregate")
    graph.add_edge("aggregate", END)
    return graph.compile()


_compiled = None


def get_graph():
    global _compiled
    if _compiled is None:
        _compiled = build_orchestrator_graph()
    return _compiled


def run(
    intent_raw: str,
    plan_mode: bool,
    session_id: str = "default",
) -> tuple[dict | None, str, list[dict[str, Any]]]:
    """Sync run (uses invoke). Prefer run_async from async code."""
    initial: OrchestratorState = {
        "intent_raw": intent_raw,
        "history": [],
        "plan_mode": plan_mode,
        "session_id": session_id,
    }
    # Sync invoke: dispatch_node is async so we need to run in new loop
    import asyncio
    final = asyncio.run(_run_graph(initial))
    return _finalize_result(final, plan_mode)


async def run_async(
    intent_raw: str,
    plan_mode: bool,
    session_id: str = "default",
    history: list[dict[str, Any]] | None = None,
) -> tuple[dict | None, str, list[dict[str, Any]]]:
    """
    Run the orchestrator. Returns (task_graph, summary, subagent_results).
    OA-06: When plan_mode is True, returns task graph only — no execution.
    """
    initial: OrchestratorState = {
        "intent_raw": intent_raw,
        "history": history or [],
        "plan_mode": plan_mode,
        "session_id": session_id,
    }
    final = await _run_graph(initial)
    return _finalize_result(final, plan_mode)


async def _run_graph(initial: OrchestratorState) -> dict[str, Any]:
    return await get_graph().ainvoke(initial)


def _finalize_result(final: dict[str, Any], plan_mode: bool) -> tuple[dict | None, str, list[dict[str, Any]]]:
    task_graph = _make_task_graph_serial(final) if (plan_mode or final.get("nodes")) else None
    summary = final.get("summary") or ""
    results = final.get("results") or {}
    subagent_results = [
        {
            "id": res.get("subagent", ""),
            "status": "done" if res.get("status") == "done" else "failed",
            "summary": res.get("summary") or (str(res.get("result")) if res.get("result") else res.get("error")),
        }
        for res in results.values()
    ]
    return task_graph, summary, subagent_results
