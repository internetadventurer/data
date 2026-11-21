"""Import Alyrova's open places data (US states and metro areas) as research runs.

@purpose  A worked example of bringing an outside dataset in: map its criteria and places onto ours, keep every value,
          unit, note and source exactly as its research wrote them, and record the import as runs so each value still
          says who checked it and when.
@why      Alyrova's "where to be based" research (tax, legal, cost, quality of life, health, hazards, travel, company
          rules) is the first deep layer for US states and metros. Re-run this when that data changes; the runs it
          writes are replaced, and the build keeps the most recently checked value for each place and criterion.

    uv run python scripts/import_alyrova.py --from ../cloud/apps/web/src/content/places
"""

from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit

import yaml

ROOT = Path(__file__).resolve().parents[1]
LEVEL = {"national": "country", "region": "region", "metro": "metro", "municipality": "city"}
SET_BY = {"national": "country", "region": "region", "municipality": "city"}
# Alyrova's group ids, kept; "travel" there means boats, aircraft and airports, so it becomes "transport" here.
GROUP = {"travel": "transport"}
GROUP_TEXT = {
    "taxes": "What a person pays: income, gains, estate, sales and property taxes.",
    "legal": "How the law protects a home, a domicile and a trust.",
    "cost": "Prices, homes, rent and income.",
    "quality": "Life expectancy, crime, clean air, broadband and commutes.",
    "health": "Doctors, health insurance and how to buy it.",
    "risk": "Floods, storms, fire and other natural hazards.",
    "transport": "Boats, aircraft and the big airports.",
    "nomad": "Registering a car and voting from a mail address, for people who live on the road.",
    "company-tax": "What a company pays: corporate, gross receipts, franchise and pass-through taxes.",
    "company-fees": "What it costs to form and keep a company.",
    "employing": "Minimum wage, unemployment insurance and non-compete rules.",
    "standard": "Population, heating and cooling days: shown, not scored.",
}


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:48]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="src", required=True, help="the folder with criteria.json and data/us.json")
    ap.add_argument("--labels", default="/tmp/aly-labels.json", help="labels extracted from Alyrova's ui.ts")
    a = ap.parse_args()
    src = Path(a.src)
    crit = json.loads((src / "criteria.json").read_text())["criteria"]
    data = json.loads((src / "data/us.json").read_text())
    labels = json.loads(Path(a.labels).read_text())

    groups = [{"id": GROUP.get(g, g), "label": label, "description": GROUP_TEXT[GROUP.get(g, g)]}
              for g, label in labels["groups"].items()]
    criteria = []
    shared = {c["id"] for c in yaml.safe_load((ROOT / "criteria/world.yaml").read_text())["criteria"]}
    for c in crit:
        if c["id"] in shared:   # defined once in world.yaml, for every level (population, life expectancy)
            continue
        lab = labels["criteria"][c["id"]]
        item = {"id": c["id"], "label": lab["label"], "description": lab["hint"], "group": GROUP.get(c["group"], c["group"]),
                "lens": c["lens"], "countries": [c["country"]], "levels": [LEVEL[x] for x in c["levels"]], "unit": c["unit"]}
        if c["better"]:
            item |= {"better": c["better"], "read": c["read"]}
        if c["rateLevel"]:
            item["set_by"] = SET_BY[c["rateLevel"]]
        item["freshness"] = c["freshness"]
        criteria.append(item)
    head = "# Imported from Alyrova's open places data by scripts/import_alyrova.py. Edit here; re-importing rewrites it.\n"
    (ROOT / "criteria/us-living.yaml").write_text(head + yaml.safe_dump({"groups": groups, "criteria": criteria},
                                                  sort_keys=False, allow_unicode=True, width=120))

    places = [{"id": "US", "level": "country", "country": "us", "parent": None, "name": "United States", "wikidata": "Q30"}]
    for p in data["places"]:
        item = {"id": p["id"], "level": LEVEL[p["level"]], "country": "us", "parent": p["parent"], "name": p["name"]}
        if p.get("code"):
            item["codes"] = {"cbsa": p["code"]}
        if p.get("regions"):
            item["regions"] = p["regions"]
        places.append(item)
    (ROOT / "places/us.yaml").write_text("# US states, DC and the largest metro areas (CBSA). Add places here.\n"
                                         + yaml.safe_dump({"places": places}, sort_keys=False, allow_unicode=True, width=120))

    # one run per Alyrova research run, with its values as the research wrote them
    runs: dict[str, dict] = defaultdict(lambda: defaultdict(dict))
    hosts: dict[str, set] = defaultdict(set)
    for pid, values in data["values"].items():
        for cid, v in values.items():
            src_ = v.get("source")
            out = {"value": v["value"]}
            unit = v.get("unit")
            want = next(c["unit"] for c in crit if c["id"] == cid)
            if unit and unit == want:
                out["unit"] = unit
            for k in ("asOf", "note"):
                if v.get(k):
                    out["as_of" if k == "asOf" else k] = v[k]
            if src_:
                out["source"] = {"url": src_["url"], "publisher": src_.get("publisher"), "status": src_["status"],
                                 "checked": src_["checked"]}
                hosts[urlsplit(src_["url"]).hostname.removeprefix("www.")].add(src_.get("publisher") or "")
            if v["value"] is not None and not src_:
                continue
            runs[v["checkedBy"]][pid][cid] = out
    for rid, values in runs.items():
        name = rid.split(":", 1)[-1]
        run = {"format": "ia-research/1", "id": f"alyrova-{name}", "title": f"Alyrova research: {name.replace('-', ' ')}",
               "by": "script:import-alyrova", "method": "import", "date": data["version"][:10].replace(".", "-"),
               "notes": f"Imported from Alyrova's open places data, version {data['version']}, run {rid}. Each value keeps "
                        "the source, status and check date that research recorded.",
               "values": values}
        out = ROOT / f"runs/2026/2026-11-20-alyrova-{name}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(run, ensure_ascii=False, indent=1) + "\n")
    # every publisher the runs cite, for sources.yaml (reviewed by hand before merging)
    found = [{"host": h, "publishers": sorted(p for p in ps if p)} for h, ps in sorted(hosts.items())]
    (ROOT / "scripts/.alyrova-hosts.json").write_text(json.dumps(found, indent=1))
    print(f"{len(criteria)} criteria, {len(places)} places, {sum(len(v) for r in runs.values() for v in r.values())} values "
          f"in {len(runs)} runs, {len(found)} hosts")


if __name__ == "__main__":
    main()
