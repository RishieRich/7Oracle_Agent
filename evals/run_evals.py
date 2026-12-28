"""python -m evals.run_evals [e1] [e2] [e3] [e5]

E1 gates      offline: drafts with a planted defect each.
E2 grounding  real checker model on a starter set of made-up posts. Extend it with real ones.
E3 ranking    real ranker model against your own top 5 in evals/e3_labels.json:
              {"2026-12-14": ["https://...", "...five links from that day's data file"]}
E5 grouping   real ranker model on pairs of made-up posts: the same event, or a near miss.
"""

import json
import sys
from statistics import mean

from brief.agents.check.agent import verify
from brief.agents.rank.agent import choose, eligible, newest_first, sanitize
from brief.config import ROOT, load_env, load_settings
from brief.llm import missing_keys
from brief.state import Context
from evals import e1_gates


def e1(context: Context) -> bool:
    results = e1_gates.run()
    for name, caught in results:
        print(f"  {'caught' if caught else 'MISSED'}  {name}")
    total = sum(caught for _, caught in results)
    print(f"E1 gates: {total}/{len(results)} caught (target: all)")
    return total == len(results)


def e2(context: Context) -> bool:
    lines = (ROOT / "evals" / "e2_grounding.jsonl").read_text(encoding="utf-8").splitlines()
    rejected = {"pass": [], "fail": []}
    for case in map(json.loads, filter(str.strip, lines)):
        flagged = bool(verify(context, case["source"], case["blurb"], case.get("why", "")))
        rejected[case["expect"]].append(flagged)
        if flagged != (case["expect"] == "fail"):
            print(f"  wrong on {case['kind']}: {case.get('why') or case['blurb']}")
    caught, false_alarms = mean(rejected["fail"]), mean(rejected["pass"])
    print(f"E2 grounding: {caught:.0%} of planted errors caught (target 90% or more), "
          f"{false_alarms:.0%} of faithful blurbs rejected (target 10% or less)")  # fmt: skip
    return caught >= 0.9 and false_alarms <= 0.1


def precision_at_5(picks: dict, url_of: dict, wanted: list[str]) -> float:
    return len({url_of[i] for i in picks["must_ids"]} & set(wanted)) / 5


def e3(context: Context) -> bool:
    path = ROOT / "evals" / "e3_labels.json"
    if not path.exists():
        print("E3 ranking: skipped, evals/e3_labels.json does not exist yet (see the top of this file)")
        return True
    ranker, baseline = [], []
    for day, wanted in json.loads(path.read_text(encoding="utf-8")).items():
        candidates = json.loads((ROOT / "data" / f"{day}.json").read_text(encoding="utf-8"))["candidates"]
        pool = eligible(candidates, set(), context.settings.pipeline)
        url_of = {c["id"]: c["url"] for c in pool}
        ranker.append(precision_at_5(choose(context, pool), url_of, wanted))
        baseline.append(precision_at_5(sanitize(newest_first(pool), pool), url_of, wanted))
    print(f"E3 ranking: precision@5 {mean(ranker):.2f} (target 0.60), newest-first {mean(baseline):.2f}")
    return mean(ranker) >= 0.6 and mean(ranker) > mean(baseline)


def e5(context: Context) -> bool:
    lines = (ROOT / "evals" / "e5_grouping.jsonl").read_text(encoding="utf-8").splitlines()
    grouped = {True: [], False: []}
    for case in map(json.loads, lines):
        base = {"group": "others", "date": "2026-12-14", "fresh": True}
        pool = [base | {"id": f"c{n}"} | post for n, post in enumerate(case["posts"])]
        merged = any(choose(context, pool)["also_ids"].values())
        grouped[case["same"]].append(merged)
        if merged != case["same"]:
            print(f"  wrong on {case['kind']}: {' / '.join(post['title'] for post in case['posts'])}")
    same, near = sum(grouped[True]), sum(grouped[False])
    print(f"E5 grouping: {same}/{len(grouped[True])} same events grouped (target 5), "
          f"{near}/{len(grouped[False])} near misses merged (target 0)")  # fmt: skip
    return same >= 5 and near == 0


def main() -> None:
    load_env()
    wanted = sys.argv[1:] or ["e1", "e2", "e3", "e5"]
    context = Context(load_settings())
    needs_models = {"e2", "e5"} & set(wanted) or (
        "e3" in wanted and (ROOT / "evals" / "e3_labels.json").exists()
    )
    if needs_models and (missing := missing_keys(context.settings.models)):
        sys.exit(f"Missing {', '.join(missing)}. Only e1 runs without keys.")
    print(f"models: {context.settings.suite}")
    passed = [{"e1": e1, "e2": e2, "e3": e3, "e5": e5}[name](context) for name in wanted]
    sys.exit(0 if all(passed) else 1)


if __name__ == "__main__":
    main()
