"""
Google Calendar API client. Uses OAuth refresh token from .env (SRS §7.1).
Uses google-auth + httpx only (no googleapiclient). CA-01 through CA-05.
"""
from __future__ import annotations

import os
from datetime import datetime
from typing import Any

import httpx
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request

_CALENDAR_BASE = "https://www.googleapis.com/calendar/v3"


def _get_credentials() -> Credentials:
    client_id = os.getenv("GOOGLE_CALENDAR_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_CALENDAR_CLIENT_SECRET")
    refresh_token = os.getenv("GOOGLE_CALENDAR_REFRESH_TOKEN")
    if not all([client_id, client_secret, refresh_token]):
        raise ValueError("GOOGLE_CALENDAR_CLIENT_ID, CLIENT_SECRET, REFRESH_TOKEN required in .env")
    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
        scopes=["https://www.googleapis.com/auth/calendar", "https://www.googleapis.com/auth/calendar.events"],
    )
    creds.refresh(Request())
    return creds


def _auth_headers() -> dict[str, str]:
    creds = _get_credentials()
    return {"Authorization": f"Bearer {creds.token}"}


def _to_rfc3339(d: str) -> str:
    if "T" in d and ("Z" in d or "+" in d):
        return d
    if "T" in d:
        return d + "Z"
    return d + "T00:00:00Z"


def _get(url: str, params: dict | None = None) -> dict:
    with httpx.Client(timeout=15.0) as client:
        r = client.get(url, params=params or {}, headers=_auth_headers())
        r.raise_for_status()
        return r.json()


def _post(url: str, json: dict) -> dict:
    with httpx.Client(timeout=15.0) as client:
        r = client.post(url, json=json, headers=_auth_headers())
        r.raise_for_status()
        return r.json() if r.content else {}


def _patch(url: str, json: dict) -> dict:
    with httpx.Client(timeout=15.0) as client:
        r = client.patch(url, json=json, headers=_auth_headers())
        r.raise_for_status()
        return r.json()


def _delete(url: str) -> None:
    with httpx.Client(timeout=15.0) as client:
        r = client.delete(url, headers=_auth_headers())
        r.raise_for_status()


# ---------------------------------------------------------------------------
# CA-01: Read events for a date range
# ---------------------------------------------------------------------------


def list_events(start_date: str, end_date: str, max_results: int = 250) -> dict[str, Any]:
    """CA-01. Returns all events between start and end in structured JSON."""
    time_min = _to_rfc3339(start_date)
    time_max = _to_rfc3339(end_date)
    url = f"{_CALENDAR_BASE}/calendars/primary/events"
    params = {"timeMin": time_min, "timeMax": time_max, "maxResults": max_results, "singleEvents": "true", "orderBy": "startTime"}
    data = _get(url, params)
    events = data.get("items", [])
    return {
        "events": [
            {"id": e.get("id"), "summary": e.get("summary", "(No title)"), "start": e.get("start"), "end": e.get("end"), "attendees": [a.get("email") for a in e.get("attendees", []) if a.get("email")], "status": e.get("status")}
            for e in events
        ],
        "count": len(events),
    }


# ---------------------------------------------------------------------------
# CA-02: Create event
# ---------------------------------------------------------------------------


def create_event(title: str, start: str, end: str, attendees: list[str], description: str | None = None) -> dict[str, Any]:
    """CA-02. Event appears in Google Calendar."""
    body = {"summary": title, "start": {"dateTime": _to_rfc3339(start), "timeZone": "UTC"}, "end": {"dateTime": _to_rfc3339(end), "timeZone": "UTC"}}
    if attendees:
        body["attendees"] = [{"email": e} for e in attendees]
    if description:
        body["description"] = description
    event = _post(f"{_CALENDAR_BASE}/calendars/primary/events", body)
    return {"id": event.get("id"), "htmlLink": event.get("htmlLink"), "status": "created"}


# ---------------------------------------------------------------------------
# CA-03: Get, update, delete event
# ---------------------------------------------------------------------------


def get_event(event_id: str) -> dict[str, Any]:
    data = _get(f"{_CALENDAR_BASE}/calendars/primary/events/{event_id}")
    return {"id": data.get("id"), "summary": data.get("summary"), "start": data.get("start"), "end": data.get("end"), "attendees": data.get("attendees", [])}


def update_event(event_id: str, patch: dict[str, Any]) -> dict[str, Any]:
    event = _patch(f"{_CALENDAR_BASE}/calendars/primary/events/{event_id}", patch)
    return {"id": event.get("id"), "status": "updated"}


def delete_event(event_id: str) -> dict[str, Any]:
    _delete(f"{_CALENDAR_BASE}/calendars/primary/events/{event_id}")
    return {"id": event_id, "status": "deleted"}


# ---------------------------------------------------------------------------
# CA-04: Find free slots
# ---------------------------------------------------------------------------


def find_free_slots(duration_minutes: int, window_start: str, window_end: str) -> dict[str, Any]:
    """CA-04. Free slots of at least duration_minutes in window."""
    time_min = _to_rfc3339(window_start)
    time_max = _to_rfc3339(window_end)
    body = {"timeMin": time_min, "timeMax": time_max, "items": [{"id": "primary"}]}
    data = _post(f"{_CALENDAR_BASE}/freeBusy", body)
    busy_list = data.get("calendars", {}).get("primary", {}).get("busy", [])

    def parse_ts(s: str) -> datetime:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))

    busy_sorted = sorted([(parse_ts(b["start"]), parse_ts(b["end"])) for b in busy_list], key=lambda x: x[0])
    window_s = parse_ts(time_min)
    window_e = parse_ts(time_max)
    delta_min = duration_minutes
    free_slots = []
    current = window_s
    for start, end in busy_sorted:
        if start > current:
            gap_minutes = (start - current).total_seconds() / 60
            if gap_minutes >= delta_min:
                free_slots.append({"start": current.isoformat(), "end": start.isoformat(), "duration_minutes": int(gap_minutes)})
        current = max(current, end)
        if current >= window_e:
            break
    if window_e > current:
        gap_minutes = (window_e - current).total_seconds() / 60
        if gap_minutes >= delta_min:
            free_slots.append({"start": current.isoformat(), "end": window_e.isoformat(), "duration_minutes": int(gap_minutes)})
    return {"free_slots": free_slots, "duration_minutes": duration_minutes}


# ---------------------------------------------------------------------------
# CA-05: Detect conflicts
# ---------------------------------------------------------------------------


def detect_conflicts(start: str, end: str) -> dict[str, Any]:
    """CA-05. Overlapping events in window."""
    data = list_events(start, end)
    events = data.get("events", [])

    def parse_ts(obj: dict | None) -> datetime | None:
        if not obj:
            return None
        s = obj.get("dateTime") or obj.get("date")
        if not s:
            return None
        return datetime.fromisoformat(s.replace("Z", "+00:00"))

    conflicts = []
    for i, a in enumerate(events):
        a_start, a_end = parse_ts(a.get("start")), parse_ts(a.get("end"))
        if not a_start or not a_end:
            continue
        for b in events[i + 1 :]:
            b_start, b_end = parse_ts(b.get("start")), parse_ts(b.get("end"))
            if not b_start or not b_end:
                continue
            if a_start < b_end and b_start < a_end:
                conflicts.append({"event_a": a.get("summary"), "event_b": b.get("summary"), "window": [start, end]})
    return {"events": events, "conflicts": conflicts, "count": len(events)}
