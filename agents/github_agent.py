"""
GitHub Agent — SRS §3.5 (GA-01 through GA-04)
GitHub API via agents/github_client. PAT from .env only. Read-only.
"""
from __future__ import annotations

import asyncio

from agents.base import BaseSubagent, TaskNode
from agents import github_client


class GitHubAgent(BaseSubagent):
    name = "github"

    # ------------------------------------------------------------------ #
    # GA-01: Fetch recent commit activity                                 #
    # ------------------------------------------------------------------ #

    async def list_commits(
        self,
        owner: str,
        repo: str,
        sha: str | None = None,
        since: str | None = None,
        until: str | None = None,
        per_page: int = 30,
        page: int = 1,
    ) -> list:
        """GA-01. Returns commits with message, timestamp, repo."""
        return await asyncio.to_thread(
            github_client.list_commits,
            owner,
            repo,
            sha=sha,
            since=since,
            until=until,
            per_page=per_page,
            page=page,
        )

    # ------------------------------------------------------------------ #
    # GA-02: Open PRs and issues                                          #
    # ------------------------------------------------------------------ #

    async def list_pull_requests(self, owner: str, repo: str, state: str = "open", per_page: int = 30) -> dict:
        """GA-02. Open PRs with title, status, author."""
        result = await asyncio.to_thread(github_client.list_pull_requests, owner, repo, state=state, per_page=per_page)
        return {"pull_requests": result}

    async def list_issues(self, owner: str, repo: str, state: str = "open", per_page: int = 30) -> dict:
        """GA-02. Open issues (excludes PRs) with title, status, author."""
        result = await asyncio.to_thread(github_client.list_issues, owner, repo, state=state, per_page=per_page)
        return {"issues": result}

    # ------------------------------------------------------------------ #
    # GA-03: Developer activity report                                    #
    # ------------------------------------------------------------------ #

    async def get_activity_report(
        self,
        owner: str,
        repo: str,
        since: str,
        until: str | None = None,
        per_page_commits: int = 100,
    ) -> dict:
        """GA-03. Commit count, active repos, authors for the period."""
        return await asyncio.to_thread(
            github_client.get_activity_report,
            owner,
            repo,
            since,
            until=until,
            per_page_commits=per_page_commits,
        )

    # ------------------------------------------------------------------ #
    # GA-04: Repository structure                                         #
    # ------------------------------------------------------------------ #

    async def get_repo_contents(self, owner: str, repo: str, path: str = "") -> dict:
        """GA-04. Root or path contents (files/dirs)."""
        result = await asyncio.to_thread(github_client.get_repo_contents, owner, repo, path)
        return {"contents": result}

    async def get_repo_tree(self, owner: str, repo: str, tree_sha: str = "HEAD", recursive: bool = True) -> dict:
        """GA-04. Full tree (directory tree and key file list)."""
        return await asyncio.to_thread(github_client.get_repo_tree, owner, repo, tree_sha, recursive)

    # ------------------------------------------------------------------ #
    # BaseSubagent: route tool_call                                       #
    # ------------------------------------------------------------------ #

    async def _execute(self, node: TaskNode) -> dict:
        params = node.result or {}
        match node.tool_call:
            case "github.list_commits":
                data = await self.list_commits(
                    params["owner"],
                    params["repo"],
                    sha=params.get("sha"),
                    since=params.get("since"),
                    until=params.get("until"),
                    per_page=params.get("per_page", 30),
                    page=params.get("page", 1),
                )
                return {"commits": data}
            case "github.list_pull_requests":
                return await self.list_pull_requests(
                    params["owner"],
                    params["repo"],
                    state=params.get("state", "open"),
                    per_page=params.get("per_page", 30),
                )
            case "github.list_issues":
                return await self.list_issues(
                    params["owner"],
                    params["repo"],
                    state=params.get("state", "open"),
                    per_page=params.get("per_page", 30),
                )
            case "github.get_activity_report":
                return await self.get_activity_report(
                    params["owner"],
                    params["repo"],
                    params["since"],
                    until=params.get("until"),
                    per_page_commits=params.get("per_page_commits", 100),
                )
            case "github.get_repo_contents":
                return await self.get_repo_contents(
                    params["owner"],
                    params["repo"],
                    params.get("path", ""),
                )
            case "github.get_repo_tree":
                return await self.get_repo_tree(
                    params["owner"],
                    params["repo"],
                    tree_sha=params.get("tree_sha", "HEAD"),
                    recursive=params.get("recursive", True),
                )
            case _:
                raise ValueError(f"GitHubAgent: unknown tool_call '{node.tool_call}'")
