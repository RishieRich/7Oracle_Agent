"""E1: drafts with one planted defect each. The gate must catch each one, for the right reason."""

from copy import deepcopy

from brief.nodes.gate import problems
from brief.tools.facts import norm_url

SITE = "https://example.com/blog"


def url(n: int) -> str:
    return f"{SITE}/post-{n}"


def item(n: int) -> dict:
    return {
        "title": f"Post {n}", "url": url(n), "source": "Sample", "lab": "others", "date": "2026-12-12",
        "blurb": "A sample blurb.", "why": "A sample reason.", "checked": True, "thin": False,
    }  # fmt: skip


GOOD = {
    "must": [item(1), item(2)],
    "radar": [{"lab": "others", "items": [{"title": "Post 8", "url": url(8), "date": "2026-12-12"}]}],
    "learn": [],
    "action": {"url": url(1)},
    "summary": "Two sample posts.",
    "health": {"sources": [{"status": "ok"}]},
}
KNOWN = {url(n) for n in range(1, 9)}
RECENT = {norm_url(url(9))}

# name, part of the message the gate must produce, the planted defect
DEFECTS = [
    ("index page link", "index page", lambda d: d["radar"][0]["items"][0].update(url=SITE)),
    ("invented link", "not collected", lambda d: d["must"][0].update(url=f"{SITE}/made-up")),
    ("invented also link", "not collected", lambda d: d["must"][0].update(also=[item(10)])),
    ("repeated pick", "repeats a recent pick", lambda d: d["must"][1].update(url=url(9))),
    ("vague date", "not YYYY-MM-DD", lambda d: d["learn"].append({"url": url(3), "date": "late Nov"})),
    ("http link", "not an https link", lambda d: d["must"][1].update(url="http://example.com/blog/post-2")),
    ("six must-reads", "must has 6", lambda d: d.update(must=[item(n) for n in range(1, 7)])),
    ("missing why", "missing why", lambda d: d["must"][0].update(why="")),
    ("unknown lab", "unknown lab", lambda d: d["radar"][0].update(lab="meta")),
    ("bad health state", "unknown health state", lambda d: d["health"]["sources"][0].update(status="green")),
    ("unchecked item", "unchecked", lambda d: d["must"][0].update(checked=False)),
    ("action off the list", "action does not point", lambda d: d["action"].update(url=url(3))),
    ("link in the text", "link in the text", lambda d: d["must"][0].update(why="See https://x.example")),
    ("made-up number", "numbers that no must-read has", lambda d: d.update(summary="Costs fell 40%.")),
]


def check(draft: dict) -> list[str]:
    return problems(draft, KNOWN, {norm_url(SITE)}, RECENT)


def run() -> list[tuple[str, bool]]:
    results = []
    for name, message, plant in DEFECTS:
        draft = deepcopy(GOOD)
        plant(draft)
        results.append((name, any(message in found for found in check(draft))))
    return results
