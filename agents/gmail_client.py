"""
Gmail API client. OAuth from .env only (EA-05: credentials never in prompt).
Uses google-auth + httpx. EA-01 through EA-05.
"""
from __future__ import annotations

import base64
import os
from email.mime.text import MIMEText
from typing import Any

import httpx
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request

_GMAIL_BASE = "https://gmail.googleapis.com/gmail/v1/users/me"


def _get_credentials() -> Credentials:
    """EA-05: credentials from .env only."""
    client_id = os.getenv("GMAIL_CLIENT_ID")
    client_secret = os.getenv("GMAIL_CLIENT_SECRET")
    refresh_token = os.getenv("GMAIL_REFRESH_TOKEN")
    if not all([client_id, client_secret, refresh_token]):
        raise ValueError("GMAIL_CLIENT_ID, GMAIL_CLIENT_SECRET, GMAIL_REFRESH_TOKEN required in .env")
    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
        scopes=[
            "https://www.googleapis.com/auth/gmail.readonly",
            "https://www.googleapis.com/auth/gmail.send",
            "https://www.googleapis.com/auth/gmail.modify",
        ],
    )
    creds.refresh(Request())
    return creds


def _auth_headers() -> dict[str, str]:
    creds = _get_credentials()
    return {"Authorization": f"Bearer {creds.token}"}


def _get(url: str, params: dict | None = None) -> dict:
    with httpx.Client(timeout=15.0) as client:
        r = client.get(url, params=params or {}, headers=_auth_headers())
        r.raise_for_status()
        return r.json()


def _post(url: str, json: dict | None = None) -> dict:
    with httpx.Client(timeout=15.0) as client:
        r = client.post(url, json=json, headers=_auth_headers())
        r.raise_for_status()
        return r.json() if r.content else {}


def _decode_payload(payload: dict) -> str:
    """Decode body from message payload (plain or multipart)."""
    if not payload:
        return ""
    if payload.get("body", {}).get("data"):
        return base64.urlsafe_b64decode(payload["body"]["data"]).decode("utf-8", errors="replace")
    for part in payload.get("parts", []):
        if part.get("mimeType") == "text/plain" and part.get("body", {}).get("data"):
            return base64.urlsafe_b64decode(part["body"]["data"]).decode("utf-8", errors="replace")
    return ""


def _header(payload: dict, name: str) -> str:
    for h in payload.get("headers", []):
        if h.get("name", "").lower() == name.lower():
            return h.get("value", "")
    return ""


# ---------------------------------------------------------------------------
# EA-01: Retrieve and summarize inbox by filter (unread, sender, date)
# ---------------------------------------------------------------------------


def list_inbox(
    q: str = "is:unread",
    max_results: int = 50,
) -> dict[str, Any]:
    """EA-01. Returns structured list of email summaries. q can be is:unread, from:x, after:date."""
    data = _get(f"{_GMAIL_BASE}/messages", {"q": q, "maxResults": max_results})
    messages = data.get("messages", [])
    summaries = []
    for m in messages:
        mid = m.get("id")
        detail = _get(f"{_GMAIL_BASE}/messages/{mid}", {"format": "metadata", "metadataHeaders": "From,Subject,Date"})
        payload = detail.get("payload", {})
        summaries.append({
            "id": mid,
            "threadId": detail.get("threadId"),
            "snippet": detail.get("snippet", ""),
            "from": _header(payload, "From"),
            "subject": _header(payload, "Subject"),
            "date": _header(payload, "Date"),
            "labelIds": detail.get("labelIds", []),
        })
    return {"messages": summaries, "count": len(summaries)}


# ---------------------------------------------------------------------------
# EA-02: Draft reply (stored in Drafts folder)
# ---------------------------------------------------------------------------


def create_draft(to: str, subject: str, body_plain: str, reply_to_message_id: str | None = None, reply_to_thread_id: str | None = None) -> dict[str, Any]:
    """EA-02. Creates draft in Gmail Drafts folder."""
    msg = MIMEText(body_plain, "plain", "utf-8")
    msg["To"] = to
    msg["Subject"] = subject
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("ascii")
    message_body = {"raw": raw}
    if reply_to_thread_id:
        message_body["threadId"] = reply_to_thread_id
    draft = _post(f"{_GMAIL_BASE}/drafts", {"message": message_body})
    return {"id": draft.get("id"), "message": draft.get("message"), "status": "draft"}


# ---------------------------------------------------------------------------
# EA-03: Send only after pre_send hook confirmation (HK-01)
# ---------------------------------------------------------------------------


def send_draft(draft_id: str) -> dict[str, Any]:
    """EA-03: Call only after pre_send returns True. Sends the draft (HK-01)."""
    data = _post(f"{_GMAIL_BASE}/drafts/send", {"id": draft_id})
    return {"id": data.get("id"), "threadId": data.get("threadId"), "status": "sent"}


def send_message_raw(to: str, subject: str, body_plain: str) -> dict[str, Any]:
    """Send new message (raw). EA-03: must be gated by pre_send in agent."""
    msg = MIMEText(body_plain, "plain", "utf-8")
    msg["To"] = to
    msg["Subject"] = subject
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("ascii")
    data = _post(f"{_GMAIL_BASE}/messages/send", {"raw": raw})
    return {"id": data.get("id"), "threadId": data.get("threadId"), "status": "sent"}


# ---------------------------------------------------------------------------
# EA-04: Label or archive
# ---------------------------------------------------------------------------


def modify_labels(
    message_id: str,
    add_label_ids: list[str] | None = None,
    remove_label_ids: list[str] | None = None,
) -> dict[str, Any]:
    """EA-04. Add/remove labels; use TRASH, UNREAD, READ, etc."""
    body = {}
    if add_label_ids:
        body["addLabelIds"] = add_label_ids
    if remove_label_ids:
        body["removeLabelIds"] = remove_label_ids
    if not body:
        return {"id": message_id, "status": "unchanged"}
    data = _post(f"{_GMAIL_BASE}/messages/{message_id}/modify", body)
    return {"id": data.get("id"), "labelIds": data.get("labelIds"), "status": "modified"}


def archive_message(message_id: str) -> dict[str, Any]:
    """Remove INBOX label (archive)."""
    return modify_labels(message_id, remove_label_ids=["INBOX"])


def list_labels() -> dict[str, Any]:
    """List all labels for EA-04."""
    data = _get(f"{_GMAIL_BASE}/labels")
    return {"labels": [{"id": l["id"], "name": l["name"], "type": l.get("type")} for l in data.get("labels", [])]}


# ---------------------------------------------------------------------------
# Get single message (for reply context)
# ---------------------------------------------------------------------------


def get_message(message_id: str, format: str = "full") -> dict[str, Any]:
    """Get one message; format full for body."""
    data = _get(f"{_GMAIL_BASE}/messages/{message_id}", {"format": format})
    payload = data.get("payload", {})
    return {
        "id": data.get("id"),
        "threadId": data.get("threadId"),
        "snippet": data.get("snippet"),
        "from": _header(payload, "From"),
        "to": _header(payload, "To"),
        "subject": _header(payload, "Subject"),
        "date": _header(payload, "Date"),
        "body": _decode_payload(payload) if format == "full" else "",
        "labelIds": data.get("labelIds", []),
    }
