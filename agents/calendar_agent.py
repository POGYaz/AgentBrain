"""
Calendar Agent — SRS §3.2 (CA-01 through CA-05)
Uses Google Calendar API via agents/calendar_client. OAuth from .env only.
Inherits BaseSubagent; system prompt from prompts/calendar.yaml (NFR-M3).
"""
from __future__ import annotations

import asyncio

from agents.base import BaseSubagent, HookContext, NodeResult, TaskNode
from agents import calendar_client
from hooks.gate.pre_write import pre_write


class CalendarAgent(BaseSubagent):
    name = "calendar"

    # ------------------------------------------------------------------ #
    # CA-01: Read events for a date range                                 #
    # ------------------------------------------------------------------ #

    async def list_events(self, start_date: str, end_date: str) -> dict:
        """CA-01 — returns all events between start and end in structured JSON."""
        return await asyncio.to_thread(
            calendar_client.list_events,
            start_date,
            end_date,
        )

    # ------------------------------------------------------------------ #
    # CA-02: Create event (title, time, attendees); pre_write gate         #
    # ------------------------------------------------------------------ #

    async def create_event(
        self,
        ctx: HookContext,
        title: str,
        start: str,
        end: str,
        attendees: list[str],
    ) -> dict:
        """CA-02 — create event. pre_write hook blocks until user confirms."""
        confirmed = await pre_write(ctx, resource="gcal.event", before={}, after={
            "title": title, "start": start, "end": end, "attendees": attendees,
        })
        if not confirmed:
            return {"status": "cancelled"}
        return await asyncio.to_thread(
            calendar_client.create_event,
            title, start, end, attendees or [],
        )

    # ------------------------------------------------------------------ #
    # CA-03: Update and delete existing events                            #
    # ------------------------------------------------------------------ #

    async def update_event(self, ctx: HookContext, event_id: str, patch: dict) -> dict:
        """CA-03 — update existing event."""
        existing = await asyncio.to_thread(calendar_client.get_event, event_id)
        confirmed = await pre_write(ctx, resource="gcal.event", before=existing, after=patch)
        if not confirmed:
            return {"status": "cancelled"}
        return await asyncio.to_thread(calendar_client.update_event, event_id, patch)

    async def delete_event(self, ctx: HookContext, event_id: str) -> dict:
        """CA-03 — delete event."""
        existing = await asyncio.to_thread(calendar_client.get_event, event_id)
        confirmed = await pre_write(ctx, resource="gcal.event", before=existing, after={})
        if not confirmed:
            return {"status": "cancelled"}
        return await asyncio.to_thread(calendar_client.delete_event, event_id)

    # ------------------------------------------------------------------ #
    # CA-04: Find free time slots (duration + window)                     #
    # ------------------------------------------------------------------ #

    async def find_free_slots(self, duration_minutes: int, window_start: str, window_end: str) -> dict:
        """CA-04 — at least one slot or explicitly none found."""
        return await asyncio.to_thread(
            calendar_client.find_free_slots,
            duration_minutes,
            window_start,
            window_end,
        )

    # ------------------------------------------------------------------ #
    # CA-05: Detect scheduling conflicts in window                        #
    # ------------------------------------------------------------------ #

    async def detect_conflicts(self, start: str, end: str) -> dict:
        """CA-05 — conflict list when overlapping events in requested window."""
        return await asyncio.to_thread(calendar_client.detect_conflicts, start, end)

    # ------------------------------------------------------------------ #
    # BaseSubagent: route tool_call to method                              #
    # ------------------------------------------------------------------ #

    async def _execute(self, node: TaskNode) -> dict:
        params = node.result or {}
        match node.tool_call:
            case "calendar.list_events":
                return await self.list_events(params["start_date"], params["end_date"])
            case "calendar.create_event":
                return await self.create_event(
                    HookContext(session_id=params.get("session_id", ""), node_id=node.node_id),
                    params["title"],
                    params["start"],
                    params["end"],
                    params.get("attendees", []),
                )
            case "calendar.update_event":
                return await self.update_event(
                    HookContext(session_id=params.get("session_id", ""), node_id=node.node_id),
                    params["event_id"],
                    params.get("patch", params),
                )
            case "calendar.delete_event":
                return await self.delete_event(
                    HookContext(session_id=params.get("session_id", ""), node_id=node.node_id),
                    params["event_id"],
                )
            case "calendar.get_event":
                return await asyncio.to_thread(calendar_client.get_event, params["event_id"])
            case "calendar.find_free_slots":
                return await self.find_free_slots(
                    params["duration_minutes"],
                    params["window_start"],
                    params["window_end"],
                )
            case "calendar.detect_conflicts":
                return await self.detect_conflicts(params["start"], params["end"])
            case _:
                raise ValueError(f"CalendarAgent: unknown tool_call '{node.tool_call}'")
