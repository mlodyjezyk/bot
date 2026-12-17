"""Small, best-effort DuckDuckGo search adapter for current product facts."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from ddgs import DDGS
from google.genai import types


_CURRENT_MESSAGE = re.compile(
    r"\[Current message from [^\]]+\]\s*[:\n]\s*(.*)",
    re.DOTALL | re.IGNORECASE,
)


@dataclass
class SearchResponse:
    context: str = ""
    sources: list[tuple[str, str]] = field(default_factory=list)


def latest_user_question(contents: list[types.Content]) -> str:
    """Extract only the latest user request, excluding profile and chat context."""
    for content in reversed(contents):
        if content.role not in {"user", "human"}:
            continue
        text = "\n".join(
            part.text for part in content.parts or [] if part.text
        ).strip()
        if not text:
            continue
        match = _CURRENT_MESSAGE.search(text)
        question = match.group(1).strip() if match else text
        return question[:600]
    return ""


def search_web(query: str) -> SearchResponse:
    """Search public web snippets without a paid OpenRouter search tool."""
    query = query.strip()[:600]
    if not query:
        return SearchResponse()

    try:
        results = DDGS().text(
            query,
            region="pl-pl",
            safesearch="moderate",
            max_results=5,
            backend="duckduckgo",
        )
    except Exception:
        return SearchResponse()

    sources: list[tuple[str, str]] = []
    snippets: list[str] = []
    seen_urls: set[str] = set()
    for result in results or []:
        url = str(result.get("href") or "").strip()
        if not url.startswith(("https://", "http://")) or url in seen_urls:
            continue
        title = str(result.get("title") or url).strip()[:180]
        body = str(result.get("body") or "").strip()[:800]
        seen_urls.add(url)
        sources.append((title, url))
        snippets.append(f"{title}\n{body}\nSource: {url}")

    return SearchResponse(context="\n\n".join(snippets), sources=sources[:5])
