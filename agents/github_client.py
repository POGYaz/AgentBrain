"""
GitHub API client. PAT from .env only (SRS §7.1).
GA-01 through GA-04: commits, PRs/issues, activity report, repo structure.
"""
from __future__ import annotations

import os
from datetime import datetime
from typing import Any

import httpx

_BASE = "https://api.github.com"
_DEFAULT_HEADERS = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}


def _auth_headers() -> dict[str, str]:
    token = os.getenv("GITHUB_PERSONAL_ACCESS_TOKEN")
    if not token:
        raise ValueError("GITHUB_PERSONAL_ACCESS_TOKEN required in .env")
    return {**_DEFAULT_HEADERS, "Authorization": f"Bearer {token}"}


def _get(path: str, params: dict | None = None) -> dict | list:
    with httpx.Client(timeout=15.0) as client:
        r = client.get(f"{_BASE}{path}", params=params or {}, headers=_auth_headers())
        r.raise_for_status()
        return r.json()


# ---------------------------------------------------------------------------
# GA-01: Fetch recent commit activity (message, timestamp, repo)
# ---------------------------------------------------------------------------


def list_commits(
    owner: str,
    repo: str,
    sha: str | None = None,
    since: str | None = None,
    until: str | None = None,
    per_page: int = 30,
    page: int = 1,
) -> list[dict[str, Any]]:
    """GA-01. Returns commits with message, timestamp, and repo for the period."""
    params: dict[str, Any] = {"per_page": per_page, "page": page}
    if sha:
        params["sha"] = sha
    if since:
        params["since"] = since
    if until:
        params["until"] = until
    raw = _get(f"/repos/{owner}/{repo}/commits", params)
    out = []
    for c in raw:
        commit = c.get("commit", {})
        out.append({
            "sha": c.get("sha"),
            "message": (commit.get("message") or "").strip().split("\n")[0],
            "timestamp": commit.get("author", {}).get("date"),
            "repo": f"{owner}/{repo}",
            "author": commit.get("author", {}).get("name") or c.get("author", {}).get("login"),
        })
    return out


# ---------------------------------------------------------------------------
# GA-02: Summarize open PRs and issues (title, status, author)
# ---------------------------------------------------------------------------


def list_pull_requests(owner: str, repo: str, state: str = "open", per_page: int = 30) -> list[dict[str, Any]]:
    """GA-02. Open PRs with title, status, author."""
    raw = _get(f"/repos/{owner}/{repo}/pulls", {"state": state, "per_page": per_page})
    return [
        {"number": pr["number"], "title": pr["title"], "state": pr["state"], "author": pr.get("user", {}).get("login"), "url": pr.get("html_url")}
        for pr in raw
    ]


def list_issues(owner: str, repo: str, state: str = "open", per_page: int = 30) -> list[dict[str, Any]]:
    """GA-02. Open issues (excludes PRs) with title, status, author."""
    raw = _get(f"/repos/{owner}/{repo}/issues", {"state": state, "per_page": per_page})
    return [
        {"number": i["number"], "title": i["title"], "state": i["state"], "author": i.get("user", {}).get("login"), "url": i.get("html_url"), "is_pull": "pull_request" in i}
        for i in raw
        if "pull_request" not in i
    ]


# ---------------------------------------------------------------------------
# GA-03: Developer activity report (commit count, lines changed, active repos)
# ---------------------------------------------------------------------------


def get_activity_report(
    owner: str,
    repo: str,
    since: str,
    until: str | None = None,
    per_page_commits: int = 100,
) -> dict[str, Any]:
    """GA-03. Report: commit count, active repos, optional lines changed (from commit list)."""
    params: dict[str, Any] = {"since": since, "per_page": per_page_commits}
    if until:
        params["until"] = until
    raw = _get(f"/repos/{owner}/{repo}/commits", params)
    commit_count = len(raw)
    authors: set[str] = set()
    for c in raw:
        commit = c.get("commit", {})
        authors.add(commit.get("author", {}).get("name") or commit.get("author", {}).get("email") or "unknown")
    return {
        "repo": f"{owner}/{repo}",
        "since": since,
        "until": until,
        "commit_count": commit_count,
        "active_repos": [f"{owner}/{repo}"],
        "authors": list(authors),
    }


# ---------------------------------------------------------------------------
# GA-04: Repository structure (directory tree, key file list)
# ---------------------------------------------------------------------------


def get_repo_contents(owner: str, repo: str, path: str = "") -> list[dict[str, Any]]:
    """GA-04. Root or path contents: name, type (file/dir), path, sha."""
    p = f"/repos/{owner}/{repo}/contents/{path}" if path else f"/repos/{owner}/{repo}/contents"
    raw = _get(p)
    if not isinstance(raw, list):
        return [{"name": raw.get("name"), "type": raw.get("type"), "path": raw.get("path"), "sha": raw.get("sha")}]
    return [{"name": x.get("name"), "type": x.get("type"), "path": x.get("path"), "sha": x.get("sha")} for x in raw]


def get_repo_tree(owner: str, repo: str, tree_sha: str = "HEAD", recursive: bool = True) -> dict[str, Any]:
    """GA-04. Git tree: directory tree and key file list."""
    raw = _get(f"/repos/{owner}/{repo}/git/trees/{tree_sha}", {"recursive": "1" if recursive else "0"})
    tree = raw.get("tree", [])
    return {
        "sha": raw.get("sha"),
        "truncated": raw.get("truncated", False),
        "tree": [{"path": t.get("path"), "type": t.get("type"), "size": t.get("size")} for t in tree],
    }
