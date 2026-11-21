"""`ia-data`: check the research, build the release the app imports, and hand out the work still to do.

    uv run ia-data check                      # every file, every rule; exit 1 on an error
    uv run ia-data build                      # check, then write dist/ (the release, the coverage report, the queue)
    uv run ia-data queue --criterion population --level metro --limit 25 > batch.json
    uv run ia-data new-run us-metro-population --by @you --method manual [--from batch.json]
    uv run ia-data report                     # coverage by criterion, with what's overdue today
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

from .check import build, check, coverage, current, queue
from .load import ROOT, load

DIST = ROOT / "dist"


def _dump(obj: object) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=False) + "\n"


def cmd_check(args: argparse.Namespace) -> int:
    repo = load(args.root)
    check(repo)
    for p in repo.problems:
        if p.severity == "error" or args.warnings:
            print(p, file=sys.stderr)
    warnings = len(repo.problems) - len(repo.errors)
    print(f"{len(repo.criteria)} criteria, {len(repo.places)} places, {len(repo.runs)} runs, "
          f"{len(repo.authorities)} jurisdiction files: {len(repo.errors)} errors, {warnings} warnings"
          + ("" if args.warnings or not warnings else " (--warnings to list them)"))
    return 1 if repo.errors else 0


def cmd_build(args: argparse.Namespace) -> int:
    if cmd_check(args):
        return 1
    repo = load(args.root)
    release = build(repo)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "ia-research.json").write_text(json.dumps(release, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    (out / "coverage.md").write_text(report(repo), encoding="utf-8")
    print(f"dist/ia-research.json version {release['version']}: {release['totals']['values']} values, "
          f"{release['totals']['authorities']} authorities")
    return 0


def report(repo, today: dt.date | None = None) -> str:
    cur = current(repo)
    rows = coverage(repo, cur, today)
    lines = ["# Coverage", "", "Read: the research opened the page and it shows the value. Found: weaker evidence. "
             "Missing: unknown or not researched yet.", "", "| Criterion | Level | Places | Read | Found | Missing |",
             "| --- | --- | ---: | ---: | ---: | ---: |"]
    for r in rows:
        lines.append(f"| {r['criterion']} | {r['level']} | {r['places']} | {r['read']} | {r['found']} | {r['missing']} |")
    t = {k: sum(r[k] for r in rows) for k in ("places", "read", "found", "missing")}
    lines += ["", f"In all: {t['read']} read, {t['found']} found, {t['missing']} missing.", ""]
    if today:
        late = sum(r.get("overdue", 0) for r in rows)
        lines.append(f"Due for a check on {today.isoformat()}: {late}.\n")
    return "\n".join(lines)


def cmd_report(args: argparse.Namespace) -> int:
    print(report(load(args.root), dt.date.today()))
    return 0


def cmd_queue(args: argparse.Namespace) -> int:
    repo = load(args.root)
    items = queue(repo, current(repo), dt.date.today())
    if args.criterion:
        items = [i for i in items if i["criterion"] in args.criterion]
    if args.level:
        items = [i for i in items if i["level"] == args.level]
    if args.country:
        items = [i for i in items if repo.places[i["place"]].country == args.country]
    if args.why:
        items = [i for i in items if i["why"] == args.why]
    items = items[: args.limit] if args.limit else items
    crit = {i["criterion"] for i in items}
    print(_dump({"criteria": [repo.criteria[c].model_dump(mode="json", by_alias=True, exclude_none=True) for c in sorted(crit)],
                 "items": items}))
    return 0


def cmd_new_run(args: argparse.Namespace) -> int:
    today = dt.date.today()
    values: dict[str, dict[str, object]] = {}
    if args.from_:
        for i in json.loads(Path(args.from_).read_text())["items"]:
            values.setdefault(i["place"], {})[i["criterion"]] = {"value": None, "note": "Not researched yet."}
    run = {"format": "ia-research/1", "id": args.id, "title": args.title or args.id.replace("-", " ").capitalize(),
           "by": args.by, "method": args.method, **({"prompt": "research/PROMPT.md"} if args.method == "agent" else {}),
           "date": today.isoformat(), "values": values}
    path = args.root / "runs" / str(today.year) / f"{today.isoformat()}-{args.id}.json"
    if path.exists():
        print(f"{path} already exists", file=sys.stderr)
        return 1
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_dump(run), encoding="utf-8")
    print(path.relative_to(args.root))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="ia-data", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=ROOT, help=argparse.SUPPRESS)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="check every file")
    c.add_argument("--warnings", action="store_true", help="list warnings too")
    c.set_defaults(fn=cmd_check)
    b = sub.add_parser("build", help="check, then write dist/")
    b.add_argument("--out", default=str(DIST))
    b.add_argument("--warnings", action="store_true")
    b.set_defaults(fn=cmd_build)
    r = sub.add_parser("report", help="coverage, with what is overdue today")
    r.set_defaults(fn=cmd_report)
    q = sub.add_parser("queue", help="what is still to research, as JSON")
    q.add_argument("--criterion", action="append")
    q.add_argument("--level")
    q.add_argument("--country")
    q.add_argument("--why", choices=["missing", "overdue", "found"])
    q.add_argument("--limit", type=int, default=0)
    q.set_defaults(fn=cmd_queue)
    n = sub.add_parser("new-run", help="start a run file")
    n.add_argument("id")
    n.add_argument("--by", required=True, help="your handle (@you), script:<name> or agent:<name>")
    n.add_argument("--method", choices=["manual", "script", "agent", "import"], default="manual")
    n.add_argument("--title")
    n.add_argument("--from", dest="from_", help="a queue file: start with its items, every value empty")
    n.set_defaults(fn=cmd_new_run)
    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
