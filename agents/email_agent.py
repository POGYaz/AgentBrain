"""
Email Agent — SRS §3.3 (EA-01 through EA-05)
Gmail API via agents/gmail_client. OAuth from .env only (EA-05).
EA-03 + EA-05 critical: never send without pre_send; credentials never in prompt.
"""
from __future__ import annotations

import asyncio

from agents.base import BaseSubagent, HookContext, TaskNode
from agents import gmail_client
from hooks.gate.pre_send import pre_send


class EmailAgent(BaseSubagent):
    name = "email"

    # ------------------------------------------------------------------ #
    # EA-01: Retrieve and summarize inbox by filter (unread, sender, date) #
    # ------------------------------------------------------------------ #

    async def list_inbox(self, q: str = "is:unread", max_results: int = 50) -> dict:
        """EA-01. Returns structured list of email summaries."""
        return await asyncio.to_thread(gmail_client.list_inbox, q=q, max_results=max_results)

    # ------------------------------------------------------------------ #
    # EA-02: Draft reply (stored in Drafts)                               #
    # ------------------------------------------------------------------ #

    async def draft_reply(
        self,
        to: str,
        subject: str,
        body_plain: str,
        reply_to_thread_id: str | None = None,
    ) -> dict:
        """EA-02. Draft is stored in Gmail Drafts folder."""
        return await asyncio.to_thread(
            gmail_client.create_draft,
            to=to,
            subject=subject,
            body_plain=body_plain,
            reply_to_thread_id=reply_to_thread_id,
        )

    # ------------------------------------------------------------------ #
    # EA-03: Send only after pre_send hook confirmation (HK-01)           #
    # ------------------------------------------------------------------ #

    async def send_email(self, ctx: HookContext, draft_id: str, to: str, subject: str, body_snippet: str = "") -> dict:
        """EA-03 critical: no send without pre_send. HK-01 blocks until user confirms."""
        confirmed = await pre_send(ctx, draft={"draft_id": draft_id, "to": to, "subject": subject, "snippet": body_snippet})
        if not confirmed:
            return {"status": "cancelled"}
        return await asyncio.to_thread(gmail_client.send_draft, draft_id)

    async def send_message_direct(self, ctx: HookContext, to: str, subject: str, body_plain: str) -> dict:
        """Send new message (no draft). EA-03: still gated by pre_send."""
        confirmed = await pre_send(ctx, draft={"to": to, "subject": subject, "snippet": body_plain[:200]})
        if not confirmed:
            return {"status": "cancelled"}
        return await asyncio.to_thread(gmail_client.send_message_raw, to=to, subject=subject, body_plain=body_plain)

    # ------------------------------------------------------------------ #
    # EA-04: Label or archive                                             #
    # ------------------------------------------------------------------ #

    async def label_or_archive(self, message_id: str, add_labels: list[str] | None = None, remove_labels: list[str] | None = None) -> dict:
        """EA-04. add_labels/remove_labels (e.g. UNREAD, INBOX for archive)."""
        return await asyncio.to_thread(
            gmail_client.modify_labels,
            message_id,
            add_label_ids=add_labels,
            remove_label_ids=remove_labels,
        )

    async def archive_message(self, message_id: str) -> dict:
        return await asyncio.to_thread(gmail_client.archive_message, message_id)

    async def list_labels(self) -> dict:
        return await asyncio.to_thread(gmail_client.list_labels)

    # ------------------------------------------------------------------ #
    # Helpers                                                             #
    # ------------------------------------------------------------------ #

    async def get_message(self, message_id: str) -> dict:
        return await asyncio.to_thread(gmail_client.get_message, message_id)

    # ------------------------------------------------------------------ #
    # BaseSubagent: route tool_call                                        #
    # ------------------------------------------------------------------ #

    async def _execute(self, node: TaskNode) -> dict:
        params = node.result or {}
        session_id = params.get("session_id", "")
        ctx = HookContext(session_id=session_id, node_id=node.node_id)
        match node.tool_call:
            case "email.list_inbox":
                return await self.list_inbox(
                    q=params.get("q", "is:unread"),
                    max_results=params.get("max_results", 50),
                )
            case "email.draft_reply":
                return await self.draft_reply(
                    to=params["to"],
                    subject=params["subject"],
                    body_plain=params["body"],
                    reply_to_thread_id=params.get("reply_to_thread_id"),
                )
            case "email.send_email":
                return await self.send_email(
                    ctx,
                    draft_id=params["draft_id"],
                    to=params.get("to", ""),
                    subject=params.get("subject", ""),
                    body_snippet=params.get("body_snippet", ""),
                )
            case "email.send_message":
                return await self.send_message_direct(
                    ctx,
                    to=params["to"],
                    subject=params["subject"],
                    body_plain=params["body"],
                )
            case "email.modify_labels":
                return await self.label_or_archive(
                    params["message_id"],
                    add_labels=params.get("add_label_ids") or params.get("add_labels"),
                    remove_labels=params.get("remove_label_ids") or params.get("remove_labels"),
                )
            case "email.archive":
                return await self.archive_message(params["message_id"])
            case "email.list_labels":
                return await self.list_labels()
            case "email.get_message":
                return await self.get_message(params["message_id"])
            case _:
                raise ValueError(f"EmailAgent: unknown tool_call '{node.tool_call}'")
