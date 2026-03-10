"""
Web Research client.
WA-01..WA-04 using public web search + URL fetch via httpx.
"""
from __future__ import annotations

import html
import re
from urllib.parse import quote_plus
from typing import Any

import httpx

_UA = {"User-Agent": "Mozilla/5.0 (SecondBrainAgent/1.0)"}


def _strip_tags(raw_html: str) -> str:
    no_scripts = re.sub(r"<script.*?>.*?</script>", " ", raw_html, flags=re.S | re.I)
    no_styles = re.sub(r"<style.*?>.*?</style>", " ", no_scripts, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", no_styles)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def _anti_verbatim(text: str, max_words: int = 15) -> str:
    words = text.split()
    if len(words) <= max_words:
        return text
    return " ".join(words[:max_words]) + "..."


def search_web(query: str, max_results: int = 5) -> dict[str, Any]:
    """
    WA-01, WA-03:
    - Search web and return at least top results with title/url/summary.
    - Add citation fields.
    """
    url = f"https://duckduckgo.com/html/?q={quote_plus(query)}"
    with httpx.Client(timeout=15.0, headers=_UA, follow_redirects=True) as client:
        response = client.get(url)
        response.raise_for_status()
        body = response.text

    pattern = re.compile(
        r'<a[^>]+class="result__a"[^>]+href="(?P<url>[^"]+)"[^>]*>(?P<title>.*?)</a>.*?'
        r'<a[^>]+class="result__snippet"[^>]*>(?P<snippet>.*?)</a>',
        flags=re.S,
    )
    items = []
    for match in pattern.finditer(body):
        if len(items) >= max_results:
            break
        raw_title = _strip_tags(match.group("title"))
        raw_snippet = _strip_tags(match.group("snippet"))
        items.append(
            {
                "title": raw_title,
                "url": html.unescape(match.group("url")),
                "summary": _anti_verbatim(raw_snippet, max_words=15),
                "citation": {"url": html.unescape(match.group("url")), "publication_date": None},
            }
        )

    return {"query": query, "results": items, "count": len(items)}


def fetch_url(url: str, max_chars: int = 4000) -> dict[str, Any]:
    """
    WA-02:
    Fetch and parse URL content into clean text.
    """
    with httpx.Client(timeout=20.0, headers=_UA, follow_redirects=True) as client:
        response = client.get(url)
        response.raise_for_status()
        content_type = response.headers.get("content-type", "")
        raw = response.text
    parsed_text = _strip_tags(raw)
    return {
        "url": url,
        "content_type": content_type,
        "content": parsed_text[:max_chars],
        "truncated": len(parsed_text) > max_chars,
    }

