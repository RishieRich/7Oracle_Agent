"""Ranker. Sees one compact line per post and returns IDs; code turns IDs back into links."""

import re
from collections import Counter
from collections.abc import Container, Iterable
from pathlib import Path

from langgraph.runtime import Runtime
from pydantic import BaseModel, Field

from brief.llm import ask, fence
from brief.state import Context, RunState
from brief.tools.facts import norm_url

PROMPT = (Path(__file__).parent / "prompt.md").read_text(encoding="utf-8")


class Pick(BaseModel):
    id: str
    event: str = Field(description="Who did what, in under 10 words")
    same_story: list[str] = Field(description="IDs of other new posts that report exactly this event")


class Ranking(BaseModel):
    must: list[Pick] = Field(description="Up to 5, best first")
    radar_ids: list[str] = Field(description="Other new posts worth a glance")
    learn_ids: list[str] = Field(description="Up to 5 posts from group people")


def eligible(candidates: list[dict], recent: Container[str], rules: dict) -> list[dict]:
    """The ranker never sees recent picks, so it cannot repeat one. Capped to fit the budget."""
    pool = [c for c in candidates if norm_url(c["url"]) not in recent]
    new = [c for c in pool if c["fresh"]][: rules["rank_candidates"]]
    older = [c for c in pool if not c["fresh"] and c["group"] == "people"][: rules["rank_older"]]
    return new + older


def newest_first(pool: list[dict]) -> Ranking:
    """Recency only: the offline stand-in, and the baseline the real ranker must beat."""
    must = [c for c in pool if c["fresh"]][:5]
    rest = [c for c in pool if c not in must]
    return Ranking(
        must=[Pick(id=c["id"], event="", same_story=[]) for c in must],
        radar_ids=[c["id"] for c in rest if c["group"] != "people"],
        learn_ids=[c["id"] for c in rest if c["group"] == "people"],
    )


def sanitize(ranking: Ranking, pool: list[dict]) -> dict:
    """Keep only picks the model was entitled to make: known IDs, once, right group and age."""
    by_id, used, per_lab = {c["id"]: c for c in pool}, set(), Counter()

    def take(ids, allowed, limit):
        out = []
        for raw in ids:
            i = re.split(r"[\W_]+", raw)[-1]  # models sometimes put the fence mark in front: 4d14cd9b-c001
            if len(out) < limit and i in by_id and i not in used and allowed(by_id[i]):
                out.append(i)
                used.add(i)
        return out

    def radar_has_room(c):
        ok = c["fresh"] and c["group"] != "people" and per_lab[c["group"]] < 4
        per_lab[c["group"]] += ok
        return ok

    def is_new(c):
        return c["fresh"]

    def can_lead(c):
        return c["fresh"] and not c.get("digest")

    also = {}  # main ID -> the other posts of its story
    for pick in ranking.must:
        if len(also) < 5 and (main := take([pick.id], can_lead, 1)):
            also[main[0]] = take(pick.same_story, is_new, len(pool))
    if not also:  # a quiet day: the best new post named elsewhere leads, so the page still updates
        also = {i: [] for i in take([*ranking.learn_ids, *ranking.radar_ids], can_lead, 1)}
    learn = take(ranking.learn_ids, lambda c: c["group"] == "people", 5)
    radar = take(ranking.radar_ids, radar_has_room, len(pool))
    return {"must_ids": list(also), "also_ids": also, "radar_ids": radar, "learn_ids": learn}


def choose(context: Context, pool: list[dict], covered: Iterable[str] = ()) -> dict:
    """`covered` holds the titles of recent stories, so that they are not picked again from another site."""
    if not pool:
        return {"must_ids": [], "also_ids": {}, "radar_ids": [], "learn_ids": []}
    limit = context.settings.pipeline["rank_summary_chars"]
    lines = "\n".join(
        f"{c['id']} | {c['source']} | {c['group']} | {c['date']} | {'new' if c['fresh'] else 'older'}"
        f" | {c['title']} | {c['summary'][:limit]}"
        for c in pool
    )
    titles = "\n".join(f"- {title}" for title in covered) or "(none)"
    user = f"READER: {context.settings.reader_text}\n\nALREADY COVERED:\n{fence(titles)}"
    user += f"\n\nPOSTS:\n{fence(lines)}"
    ranking = ask(context, "fast", Ranking, PROMPT, user, stub=lambda: newest_first(pool))
    return sanitize(ranking, pool)


def node(state: RunState, runtime: Runtime[Context]):
    covered = state["covered"]
    pool = eligible(state["candidates"], covered, runtime.context.settings.pipeline)
    picks = choose(runtime.context, pool, covered=dict.fromkeys(covered.values()))
    return {"picks": picks, "ranked": len(pool)}
