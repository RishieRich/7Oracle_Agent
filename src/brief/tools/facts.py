"""Deterministic checks shared by the checker, the gate and memory."""

import re
import unicodedata
from datetime import date

NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
LINK = re.compile(r"(?:https?://|\bwww\.)\S+", re.I)
VARIATION = re.compile("[\ufe00-\ufe0f\U000e0100-\U000e01ef]")
TRACKING = re.compile(r"(?<=[?&])(?:utm_\w+|ref)=[^&]*&?")


def norm_url(url: str) -> str:
    """Comparison key for a link. The link that gets published is never rewritten."""
    url = TRACKING.sub("", url.split("#")[0]).rstrip("?&/")
    return url.replace("http://", "https://").replace("://www.", "://")


def numbers(text: str) -> set[str]:
    return {match.replace(",", "") for match in NUMBER.findall(text)}


def unsupported_numbers(claim: str, source: str) -> list[str]:
    """Numbers, versions and dates that appear in the claim but not in its source."""
    return sorted(numbers(claim) - numbers(source))


def has_link(text: str) -> bool:
    return bool(LINK.search(text))


def visible(text: str) -> str:
    """Text without characters a person cannot see. They can carry instructions only a model reads."""
    return "".join(c for c in VARIATION.sub("", text) if unicodedata.category(c) != "Cf")


def is_iso_date(value) -> bool:
    try:
        return len(value) == 10 and bool(date.fromisoformat(value))
    except (TypeError, ValueError):
        return False
