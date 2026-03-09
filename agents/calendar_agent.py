"""
Calendar Agent — SRS §3.2 (CA-01 through CA-05)
MCP server: Google Calendar MCP  |  Auth: OAuth2  |  Rate limit: 600 req/min (TC-01)

Inherits BaseSubagent from agents/base.py.
System prompt loaded from prompts/calendar.yaml (NFR-M3).
"""
import os
import httpx
from agents.base import BaseSubagent, TaskNode, HookContext, NodeResult
from hooks.gate.pre_write import pre_write


class CalendarAgent(BaseSubagent):
    name = "calendar"  # must match prompts/calendar.yaml and the SRS subagent id

    # ------------------------------------------------------------------ #
    # Public tool methods — called by _execute() based on tool_call field  #
    # ------------------------------------------------------------------ #

    async def list_events(self, start_date: str, end_date: str) -> dict:
        """CA-01 — read events for a date range"""
        return await self._mcp_call("calendar.list_events", {
            "start_date": start_date,
            "end_date": end_date,
        })

    async def create_event(
        self,
        ctx: HookContext,
        title: str,
        start: str,
        end: str,
        attendees: list[str],
    ) -> dict:
        """CA-02 — create an event. pre_write hook blocks until user confirms."""
        confirmed = await pre_write(ctx, resource="gcal.event", before={}, after={
            "title": title, "start": start, "end": end, "attendees": attendees,
        })
        if not confirmed:
            return {"status": "cancelled"}
        return await self._mcp_call("calendar.create_event", {
            "title": title, "start": start, "end": end, "attendees": attendees,
        })

    async def update_event(self, ctx: HookContext, event_id: str, patch: dict) -> dict:
        """CA-03 — update an existing event"""
        existing = await self._mcp_call("calendar.get_event", {"event_id": event_id})
        confirmed = await pre_write(ctx, resource="gcal.event", before=existing, after=patch)
        if not confirmed:
            return {"status": "cancelled"}
        return await self._mcp_call("calendar.update_event", {"event_id": event_id, **patch})

    async def delete_event(self, ctx: HookContext, event_id: str) -> dict:
        """CA-03 — delete an event"""
        existing = await self._mcp_call("calendar.get_event", {"event_id": event_id})
        confirmed = await pre_write(ctx, resource="gcal.event", before=existing, after={})
        if not confirmed:
            return {"status": "cancelled"}
        return await self._mcp_call("calendar.delete_event", {"event_id": event_id})

    async def find_free_slots(self, duration_minutes: int, window_start: str, window_end: str) -> dict:
        """CA-04 — find free time slots"""
        return await self._mcp_call("calendar.find_free_slots", {
            "duration_minutes": duration_minutes,
            "window_start": window_start,
            "window_end": window_end,
        })

    async def detect_conflicts(self, start: str, end: str) -> dict:
        """CA-05 — detect scheduling conflicts in a window"""
        return await self._mcp_call("calendar.list_events", {
            "start_date": start,
            "end_date": end,
        })

    # ------------------------------------------------------------------ #
    # BaseSubagent interface                                               #
    # ------------------------------------------------------------------ #

    async def _execute(self, node: TaskNode) -> dict:
        """
        Route the tool_call field from the TaskNode to the correct method.
        The Orchestrator sets node.tool_call based on intent classification.
        """
        params = node.result or {}  # Orchestrator passes params via result field pre-run
        match node.tool_call:
            case "calendar.list_events":
                return await self.list_events(params["start_date"], params["end_date"])
            case "calendar.find_free_slots":
                return await self.find_free_slots(
                    params["duration_minutes"], params["window_start"], params["window_end"]
                )
            case "calendar.detect_conflicts":
                return await self.detect_conflicts(params["start"], params["end"])
            case _:
                raise ValueError(f"CalendarAgent: unknown tool_call '{node.tool_call}'")

    # ------------------------------------------------------------------ #
    # Internal MCP transport — credentials never in tool call params      #
    # SRS §7.2 — input: intent + parameters + constraints                 #
    # ------------------------------------------------------------------ #

    async def _mcp_call(self, tool: str, parameters: dict) -> dict:
        """
        All Google Calendar API access goes through the MCP server.
        The Authorization header is read from env — never passed as a parameter.
        """
        mcp_url = os.environ["GCAL_MCP_URL"]
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(mcp_url, json={
                "tool": tool,
                "parameters": parameters,
                "constraints": {"rate_limit": 600},
            })
            resp.raise_for_status()
            return resp.json()
