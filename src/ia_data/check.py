"""Checks that tie the files together, and the build: the current value of every place and criterion, with when it next
needs checking, the coverage, and the work still to do."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

from . import authorities as auth
from .load import Repo
from .models import FORMAT, FRESHNESS, Place, Run, Value


def host_of(url: str) -> str:
    return (urlsplit(url).hostname or "").removeprefix("www.")


def source_for(repo: Repo, url: str):
    h = host_of(url)
    for s in repo.sources.values():
        if any(h == x or h.endswith("." + x) for x in s.hosts):
            return s
    return None


def check(repo: Repo, today: dt.date | None = None) -> None:
    today = today or dt.date.today()
    for c in repo.criteria.values():
        if c.group not in repo.groups:
            repo.error("criteria", f"criterion {c.id} is in group {c.group}, which isn't defined")
    for p in repo.places.values():
        if p.parent is None:
            if p.level != "country":
                repo.error("places", f"{p.id} is a {p.level} with no parent")
            continue
        parent = repo.places.get(p.parent)
        if not parent:
            repo.error("places", f"{p.id} names parent {p.parent}, which isn't listed")
        elif parent.country != p.country:
            repo.error("places", f"{p.id} is in {p.country} but its parent {parent.id} is in {parent.country}")
        for r in p.regions:
            if r not in repo.places:
                repo.error("places", f"{p.id} spans {r}, which isn't listed")
    for pr in repo.profiles.values():
        for g in pr.weights:
            if g not in repo.groups:
                repo.error("profiles", f"profile {pr.id} weighs group {g}, which isn't defined")
    seen_ids: dict[str, str] = {}
    unknown_hosts: dict[str, str] = {}
    for file, run in repo.runs:
        if run.id in seen_ids:
            repo.error(file, f"run id {run.id} is also used by {seen_ids[run.id]}")
        seen_ids[run.id] = file
        if run.date > today:
            repo.error(file, "the run's date is in the future")
        if run.method == "agent" and not run.prompt:
            repo.error(file, "an agent run names the prompt it followed (`prompt`), so anyone can repeat it")
        for pid, values in run.values.items():
            place = repo.places.get(pid)
            if not place:
                repo.error(file, f"{pid} isn't a listed place (add it under places/)")
                continue
            for cid, v in values.items():
                _value(repo, file, run, place, cid, v, today, unknown_hosts)
    for h, file in sorted(unknown_hosts.items()):
        repo.warn(file, f"{h} isn't in sources.yaml; add it with its licence so the app knows what it may store")
    for file, rel in repo.relations:
        for o, row in rel.values.items():
            if o not in repo.places:
                repo.error(file, f"origin {o} isn't a listed place")
            for d in row:
                if d not in repo.places:
                    repo.error(file, f"{o} -> {d}: destination {d} isn't a listed place")
    _, problems = auth.check(repo.authorities, today)
    for sev, file, msg in problems:
        (repo.error if sev == "error" else repo.warn)(file, msg)


def _value(repo: Repo, file: str, run: Run, place: Place, cid: str, v: Value, today: dt.date, unknown: dict) -> None:
    c = repo.criteria.get(cid)
    where = f"{place.id} {cid}"
    if not c:
        repo.error(file, f"{where}: no such criterion (add it under criteria/)")
        return
    if c.from_claims(place.level):
        repo.error(file, f"{where}: at the {place.level} level this comes from the app's {c.from_.claims} claims; a run can't set it")
    if not c.applies(place):
        repo.error(file, f"{where}: {cid} is for {', '.join(c.levels)} in {', '.join(c.countries)}, not a {place.level} in {place.country}")
    if v.value is None:
        return
    if c.read == "number" and not (isinstance(v.value, int | float) and not isinstance(v.value, bool)):
        repo.error(file, f"{where}: {cid} is scored as a number, so the value must be a number (put words in `note`)")
    if c.read == "count" and not isinstance(v.value, list):
        repo.error(file, f"{where}: {cid} is scored by counting, so the value must be a list")
    if v.unit and v.unit != c.unit:
        repo.error(file, f"{where}: the unit is {v.unit} but {cid} is measured in {c.unit}")
    assert v.source is not None
    if v.source.checked > today:
        repo.error(file, f"{where}: checked in the future ({v.source.checked})")
    if v.source.checked > run.date:
        repo.warn(file, f"{where}: checked after the run's date")
    s = source_for(repo, str(v.source.url))
    if s is None:
        unknown.setdefault(host_of(str(v.source.url)), file)
    elif s.mode == "link":
        repo.error(file, f"{where}: {s.name}'s terms allow a link only, so its values can't be stored here")


@dataclass
class Current:
    value: Value
    run: Run
    file: str
    checked: dt.date
    next_check: dt.date | None
    older: int


def current(repo: Repo) -> dict[tuple[str, str], Current]:
    """The value that stands for each place and criterion: the most recently checked, a later run winning a tie."""
    out: dict[tuple[str, str], Current] = {}
    for file, run in sorted(repo.runs, key=lambda r: (r[1].date, r[0])):
        for pid, values in run.values.items():
            for cid, v in values.items():
                c = repo.criteria.get(cid)
                if not c or pid not in repo.places:
                    continue
                checked = v.source.checked if v.source else run.date
                days = FRESHNESS[c.freshness]
                nxt = checked + dt.timedelta(days=days) if days else None
                prev = out.get((pid, cid))
                if prev and prev.checked > checked:
                    out[(pid, cid)] = Current(prev.value, prev.run, prev.file, prev.checked, prev.next_check, prev.older + 1)
                    continue
                out[(pid, cid)] = Current(v, run, file, checked, nxt, (prev.older + 1) if prev else 0)
    return out


def coverage(repo: Repo, cur: dict[tuple[str, str], Current], today: dt.date | None = None) -> list[dict[str, Any]]:
    """Read, found and missing per criterion and level; with `today`, how many are overdue too."""
    rows = []
    for c in repo.criteria.values():
        for level in c.levels:
            if c.from_claims(level):
                continue
            places = [p for p in repo.places.values() if p.level == level and c.applies(p)]
            if not places:
                continue
            got = [cur.get((p.id, c.id)) for p in places]
            read = sum(1 for g in got if g and g.value.value is not None and g.value.source and g.value.source.status == "read")
            found = sum(1 for g in got if g and g.value.value is not None and g.value.source and g.value.source.status == "found")
            row = {"criterion": c.id, "level": level, "places": len(places), "read": read, "found": found,
                   "missing": len(places) - read - found}
            if today:
                row["overdue"] = sum(1 for g in got if g and g.next_check and g.next_check < today)
            rows.append(row)
    return rows


def queue(repo: Repo, cur: dict[tuple[str, str], Current], today: dt.date) -> list[dict[str, Any]]:
    """Every value still to research: missing, only found, or overdue. The research prompt works through this list."""
    out = []
    for c in repo.criteria.values():
        for p in repo.places.values():
            if not c.applies(p) or c.from_claims(p.level):
                continue
            g = cur.get((p.id, c.id))
            why = ("missing" if not g or g.value.value is None else
                   "overdue" if g.next_check and g.next_check < today else
                   "found" if g.value.source and g.value.source.status == "found" else None)
            if why:
                out.append({"place": p.id, "name": p.name, "level": p.level, "criterion": c.id, "why": why,
                            "suggested_sources": c.suggested_sources})
    return out


def build(repo: Repo, today: dt.date | None = None) -> dict[str, Any]:
    today = today or dt.date.today()   # only to parse the authorities; nothing dated goes into the output
    cur = current(repo)
    values: dict[str, dict[str, Any]] = {}
    for (pid, cid), g in sorted(cur.items()):
        v = g.value
        if v.value is None:
            continue
        values.setdefault(pid, {})[cid] = {
            "value": v.value, "unit": v.unit or repo.criteria[cid].unit, "as_of": v.as_of, "note": v.note,
            "source": {"url": str(v.source.url), "publisher": v.source.publisher, "status": v.source.status,
                       "checked": v.source.checked.isoformat()} if v.source else None,
            "run": g.run.id, "by": g.run.by, "next_check": g.next_check.isoformat() if g.next_check else None,
            "superseded": g.older,
        }
    files, _ = auth.check(repo.authorities, today)
    body = {
        "criteria": [c.model_dump(mode="json", by_alias=True, exclude_none=True) for c in repo.criteria.values()],
        "groups": [g.model_dump(mode="json") for g in repo.groups.values()],
        "places": [p.model_dump(mode="json", exclude_defaults=True) for p in repo.places.values()],
        "sources": [s.model_dump(mode="json", exclude_none=True) for s in repo.sources.values()],
        "profiles": [p.model_dump(mode="json") for p in repo.profiles.values()],
        "runs": [{"id": r.id, "title": r.title, "by": r.by, "method": r.method, "prompt": r.prompt, "date": r.date.isoformat(),
                  "file": f, "values": sum(len(v) for v in r.values.values())} for f, r in sorted(repo.runs, key=lambda x: x[1].date)],
        "values": values,
        "relations": [r.model_dump(mode="json") for _, r in repo.relations],
        "authorities": [f.model_dump(mode="json", exclude_none=True) for _, f in files],
    }
    digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:12]
    cov = coverage(repo, cur)   # no dates in the build, so the same files always build the same release
    return {
        "format": FORMAT,
        "name": "Internet Adventurer open place research",
        "licence": "CC0-1.0",
        "about": ("Facts about places, each with its source. 'read' means the research opened that page on 'checked' and "
                  "it shows the value; 'found' is weaker evidence. A place and criterion with no value is unknown: never "
                  "scored, never guessed."),
        "version": digest,
        "totals": {"values": sum(len(v) for v in values.values()), "read": sum(r["read"] for r in cov),
                   "found": sum(r["found"] for r in cov), "missing": sum(r["missing"] for r in cov),
                   "places": len(repo.places), "criteria": len(repo.criteria), "runs": len(repo.runs),
                   "jurisdictions": len(files), "authorities": sum(len(f.authorities) for _, f in files),
                   "responsibilities": sum(len(f.responsibilities) for _, f in files)},
        "coverage": cov,
        **body,
    }
