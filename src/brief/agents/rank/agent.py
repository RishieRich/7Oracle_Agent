"""Ranker. Sees one compact line per post and returns IDs; code turns IDs back into links."""

from collections import Counter
from pathlib import Path

from langgraph.runtime import Runtime
from pydantic import BaseModel, Field

from brief.config import now
from brief.llm import ask
from brief.memory import recent_picks
from brief.state import Context, RunState
from brief.tools.facts import norm_url

PROMPT = (Path(__file__).parent / "prompt.md").read_text(encoding="utf-8")


class Pick(BaseModel):
    id: str
    reason: str = Field(description="One sentence: why this matters to the reader")


class Ranking(BaseModel):
    must: list[Pick] = Field(description="Up to 5, best first")
    radar_ids: list[str] = Field(description="Other new posts worth a glance")
    learn_ids: list[str] = Field(description="Up to 5 posts from group people")


def eligible(candidates: list[dict], recent: set[str], rules: dict) -> list[dict]:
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
        must=[Pick(id=c["id"], reason=f"A recent post from {c['source']}.") for c in must],
        radar_ids=[c["id"] for c in rest if c["group"] != "people"],
        learn_ids=[c["id"] for c in rest if c["group"] == "people"],
    )


def sanitize(ranking: Ranking, pool: list[dict]) -> dict:
    """Keep only picks the model was entitled to make: known IDs, once, right group and age."""
    by_id, used, per_lab = {c["id"]: c for c in pool}, set(), Counter()

    def take(ids, allowed, limit):
        out = []
        for i in ids:
            if len(out) < limit and i in by_id and i not in used and allowed(by_id[i]):
                out.append(i)
                used.add(i)
        return out

    def radar_has_room(c):
        ok = c["fresh"] and c["group"] != "people" and per_lab[c["group"]] < 4
        per_lab[c["group"]] += ok
        return ok

    reasons = {p.id: p.reason for p in ranking.must}
    must = take([p.id for p in ranking.must], lambda c: c["fresh"], 5)
    learn = take(ranking.learn_ids, lambda c: c["group"] == "people", 5)
    radar = take(ranking.radar_ids, radar_has_room, len(pool))
    return {"must": [{"id": i, "reason": reasons[i]} for i in must], "radar_ids": radar, "learn_ids": learn}


def choose(context: Context, pool: list[dict]) -> dict:
    if not pool:
        return {"must": [], "radar_ids": [], "learn_ids": []}
    limit = context.settings.pipeline["rank_summary_chars"]
    lines = "\n".join(
        f"{c['id']} | {c['source']} | {c['group']} | {c['date']} | {'new' if c['fresh'] else 'older'}"
        f" | {c['title']} | {c['summary'][:limit]}"
        for c in pool
    )
    user = f"READER: {context.settings.reader_text}\n\nPOSTS:\n{lines}"
    ranking = ask(context, "fast", Ranking, PROMPT, user, stub=lambda: newest_first(pool))
    return sanitize(ranking, pool)


def node(state: RunState, runtime: Runtime[Context]):
    settings = runtime.context.settings
    rules = settings.pipeline
    recent = recent_picks(settings.memory_db, now().date(), rules["no_repeat_days"])
    return {"picks": choose(runtime.context, eligible(state["candidates"], recent, rules))}
