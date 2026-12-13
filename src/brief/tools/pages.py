"""Fetch a post and keep the parts a writer and a checker need."""

import re

import httpx
import trafilatura

from brief.tools.feeds import HEADERS


def trim(text: str, limit: int) -> str:
    """Keep the opening, then any later paragraph with a number in it, within the budget."""
    paragraphs = [p.strip() for p in text.split("\n") if p.strip()]
    keep, used = set(), 0
    for i, paragraph in enumerate(paragraphs):
        if used + len(paragraph) > limit * 0.6:
            break
        keep.add(i)
        used += len(paragraph)
    for i, paragraph in enumerate(paragraphs):
        if i not in keep and re.search(r"\d", paragraph) and used + len(paragraph) <= limit:
            keep.add(i)
            used += len(paragraph)
    return "\n".join(paragraphs[i] for i in sorted(keep)) or text[:limit]


def fetch_text(url: str, limit: int) -> str | None:
    """Readable page text, or None when the site blocks us or has too little to read."""
    try:
        response = httpx.get(url, timeout=25, follow_redirects=True, headers=HEADERS).raise_for_status()
    except (httpx.HTTPError, httpx.InvalidURL):
        return None
    text = trafilatura.extract(response.text, include_comments=False)
    return trim(text, limit) if text and len(text) > 300 else None
