"""Offline mode: saved posts instead of the web, stubbed replies instead of models. No keys."""

import json
import time
from dataclasses import replace
from pathlib import Path

from brief.config import ROOT, Settings, load_settings


def offline_setup(out: Path = ROOT / "build" / "offline") -> tuple[Settings, dict]:
    """Settings plus context overrides for a run that touches nothing outside `out`."""
    fixtures = json.loads((ROOT / "fixtures" / "offline.json").read_text(encoding="utf-8"))
    settings = replace(load_settings(out), sources=fixtures["sources"])

    def fetch_feed(url):
        if url not in fixtures["feeds"]:
            return [], "HTTP 404", 0.0
        entries = [
            post | {"published_parsed": time.gmtime(time.time() - post["hours_ago"] * 3600)}
            for post in fixtures["feeds"][url]
        ]
        return entries, None, 0.0

    def fetch_page(url, limit):
        return fixtures["pages"].get(url)

    return settings, {"offline": True, "fetch_feed": fetch_feed, "fetch_page": fetch_page}
