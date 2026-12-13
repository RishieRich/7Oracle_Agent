"""Deterministic checks shared by the checker, the gate and memory."""

import re
from datetime import date

NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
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


def is_iso_date(value) -> bool:
    try:
        return len(value) == 10 and bool(date.fromisoformat(value))
    except (TypeError, ValueError):
        return False
