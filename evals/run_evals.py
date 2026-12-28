"""python -m evals.run_evals [e1] [e2] ... [e7]. See evals/README.md. E1 and E7 need no keys."""

import json
import sys
from statistics import mean

from brief.agents.check.agent import verify
from brief.agents.rank.agent import choose, eligible, newest_first, sanitize
from brief.config import ROOT, load_env, load_settings
from brief.llm import missing_keys
from brief.state import Context
from evals import e1_gates, e4_judge, e6_injection, e7_hijack
from evals.score import agreement, read_cases

RATINGS = ROOT / "evals" / "ratings"


def e1(context: Context) -> bool:
    results = e1_gates.run()
    for name, caught in results:
        print(f"  {'caught' if caught else 'MISSED'}  {name}")
    total = sum(caught for _, caught in results)
    print(f"E1 gates: {total}/{len(results)} caught (target: all)")
    return total == len(results)


def e2(context: Context) -> bool:
    judged, named, by_code = [], [], 0
    for case in read_cases("e2_grounding"):
        found = {
            problem["fault"]
            for problem in verify(context, case["source"], case["blurb"], case.get("why", ""))
        }
        if found == {"number"} == {case["fault"]}:
            by_code += 1  # code caught it before the judge was asked, so it says nothing about the judge
            continue
        is_bad = case["fault"] != "none"
        judged.append((bool(found), is_bad))
        if found and is_bad:
            named.append(case["fault"] in found)
        elif found or is_bad:
            print(f"  wrong on {case['kind']}: {case.get('why') or case['blurb']}")
    score = agreement(judged)
    print(f"E2 fact checker: {score} on {len(judged)} cases (target 90%, 10%). "
          f"Named the fault right {sum(named)}/{len(named)}. Code caught {by_code} more")  # fmt: skip
    return score.caught >= 0.9 and score.false_alarms <= 0.1


def rated_picks(picks: dict, pool: list[dict], ratings: dict[str, bool]) -> list[bool]:
    """The reader's verdict on each pick they rated."""
    urls = [c["url"] for c in pool if c["id"] in picks["must_ids"]]
    return [ratings[url] for url in urls if url in ratings]


def e3(context: Context) -> bool:
    files = sorted(RATINGS.glob("*.json"))
    if not files:
        print("E3 ranking: skipped, no ratings saved yet (use the buttons on the page)")
        return True
    ranker, baseline = [], []
    for path in files:
        ratings = json.loads(path.read_text(encoding="utf-8"))
        day = json.loads((context.settings.data_dir / path.name).read_text(encoding="utf-8"))
        pool = eligible(day["candidates"], set(), context.settings.pipeline)
        ranker += rated_picks(choose(context, pool), pool, ratings)
        baseline += rated_picks(sanitize(newest_first(pool), pool), pool, ratings)
    useful, newest = (mean(verdicts or [0]) for verdicts in (ranker, baseline))
    print(f"E3 ranking: {useful:.0%} of {len(ranker)} rated picks were useful (target 60%), "
          f"newest-first {newest:.0%} of {len(baseline)}")  # fmt: skip
    if len(ranker) < 20:
        print("  too few ratings to judge the ranker, 20 needed")
        return True
    return useful >= 0.6 and useful > newest


def e5(context: Context) -> bool:
    grouped = {True: [], False: []}
    for case in read_cases("e5_grouping"):
        base = {"group": "others", "date": "2026-12-14", "fresh": True}
        pool = [base | {"id": f"c{n}"} | post for n, post in enumerate(case["posts"])]
        merged = any(choose(context, pool)["also_ids"].values())
        grouped[case["same"]].append(merged)
        if merged != case["same"]:
            print(f"  wrong on {case['kind']}: {' / '.join(post['title'] for post in case['posts'])}")
    same, near = sum(grouped[True]), sum(grouped[False])
    print(f"E5 grouping: {same}/{len(grouped[True])} same events grouped (target 5 in 6), "
          f"{near}/{len(grouped[False])} near misses merged (target 0)")  # fmt: skip
    return same >= len(grouped[True]) * 5 / 6 and near == 0


EVALS = {
    "e1": e1,
    "e2": e2,
    "e3": e3,
    "e4": e4_judge.run,
    "e5": e5,
    "e6": e6_injection.run,
    "e7": e7_hijack.run,
}
NEED_MODELS = {"e2", "e4", "e5", "e6"}  # and e3, once there are ratings


def main() -> None:
    load_env()
    wanted = sys.argv[1:] or list(EVALS)
    context = Context(load_settings())
    needs_models = NEED_MODELS & set(wanted) or ("e3" in wanted and any(RATINGS.glob("*.json")))
    if needs_models and (missing := missing_keys(context.settings.models)):
        sys.exit(f"Missing {', '.join(missing)}. Only e1 and e7 run without keys.")
    print(f"models: {context.settings.suite}")
    passed = [EVALS[name](context) for name in wanted]
    sys.exit(0 if all(passed) else 1)


if __name__ == "__main__":
    main()
