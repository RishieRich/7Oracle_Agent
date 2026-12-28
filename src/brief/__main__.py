"""python -m brief run [--offline] [--resume ID] | doctor | add-source"""

import argparse
import json
import shutil
import sys
import traceback

from pydantic import BaseModel

from brief import tracing
from brief.config import ROOT, load_env, load_settings
from brief.llm import missing_keys, structured, usable
from brief.nodes.gate import LABS
from brief.offline import offline_setup
from brief.runner import new_run_id, run_brief
from brief.tools import feeds


def run(args) -> None:
    if args.offline:
        out = ROOT / "build" / "offline"
        if not args.resume:
            shutil.rmtree(out, ignore_errors=True)  # repeatable: start with empty memory
        settings, context = offline_setup(out)
    else:
        settings, context = load_settings(), {}
        if missing := missing_keys(settings.models):
            sys.exit(f"Missing {', '.join(missing)}. Add it to .env, or try: python -m brief run --offline")

    run_id = args.resume or new_run_id()
    print(f"run {run_id}")
    try:
        state = run_brief(settings, run_id, resume=bool(args.resume), **context)
    except Exception as error:
        traceback.print_exc()
        flag = " --offline" if args.offline else ""
        command = f"python -m brief run{flag} --resume {run_id}"
        sys.exit(f"\nRun stopped: {type(error).__name__}. Resume with: {command}")

    if state["failures"]:
        print("Not published, the previous page is kept:")
        sys.exit("\n".join(f" - {failure}" for failure in state["failures"]))
    must = state["draft"]["must"]
    print(f"Published {len(must)} must-reads ({sum(item['checked'] for item in must)} checked)")
    print(settings.docs_dir / "index.html")


class Ping(BaseModel):
    ok: bool


def doctor(args) -> None:
    """Prove keys, model IDs and structured output work before a real run depends on them."""
    failed, settings = False, load_settings()
    print(f"suite: {settings.suite}")
    checks = [(role, spec) for role, main in settings.models.items() for spec in usable(main)]
    for role, spec in checks:
        try:
            structured(spec, Ping).invoke("Reply with JSON where ok is true.")
            print(f"ok    {role:8} {spec['provider']} {spec['model']}")
        except Exception as error:
            failed = True
            print(f"FAIL  {role:8} {spec['provider']} {spec['model']}: {str(error)[:200]}")
    print(f"Langfuse tracing: {'on' if tracing.langfuse_on() else 'off (keys not set)'}")
    sys.exit(failed)


def add_source(args) -> None:
    path = ROOT / "config" / "sources.json"
    sources = json.loads(path.read_text(encoding="utf-8"))
    if any(s["id"] == args.id for s in sources):
        sys.exit(f"A source with id {args.id} already exists")
    if not all(url.startswith("https://") for url in [args.site, *args.feed]):
        sys.exit("Links must start with https://")
    for url in args.feed:
        entries, error, _ = feeds.get(url)
        if error or not entries:
            sys.exit(f"{url}: {error or 'no entries'}")
    new = {"id": args.id, "name": args.name, "group": args.group, "site": args.site}
    sources.append(new | {"feeds": args.feed, "stale_days": args.stale_days})
    lines = ",\n".join("  " + json.dumps(s, ensure_ascii=False) for s in sources)
    path.write_text(f"[\n{lines}\n]\n", encoding="utf-8", newline="\n")
    print(f"Added {args.name}. It is read on the next run.")


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m brief")
    commands = parser.add_subparsers(required=True)

    command = commands.add_parser("run", help="collect, rank, write, check, publish")
    command.add_argument("--offline", action="store_true", help="saved posts and stub models, no keys")
    command.add_argument("--resume", metavar="RUN_ID", help="continue a stopped run")
    command.set_defaults(func=run)

    commands.add_parser("doctor", help="test keys and model IDs").set_defaults(func=doctor)

    command = commands.add_parser("add-source", help="test a feed and track it")
    for flag in ("--id", "--name", "--site"):
        command.add_argument(flag, required=True)
    command.add_argument("--group", required=True, choices=[*LABS, "people"])
    command.add_argument("--feed", required=True, action="append", help="repeat for mirrors")
    command.add_argument("--stale-days", type=int, default=30)
    command.set_defaults(func=add_source)

    load_env()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
