"""Write places/world.yaml: every country and territory with an ISO 3166-1 code.

@purpose  The country list research runs and rankings use, from the open country-codes dataset (ODC-PDDL).
@why      One list everyone shares, so a run on "every country" means the same 249 places for everyone.

    curl -sSo scripts/.country-codes.csv https://raw.githubusercontent.com/datasets/country-codes/main/data/country-codes.csv
    uv run python scripts/countries.py
"""

import csv
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
rows = list(csv.DictReader((ROOT / "scripts/.country-codes.csv").open(encoding="utf-8")))
places = []
for r in rows:
    iso2 = (r["ISO3166-1-Alpha-2"] or "").strip()
    if len(iso2) != 2 or iso2 == "US":   # the US is in places/us.yaml with its states
        continue
    name = (r["CLDR display name"] or r["official_name_en"]).strip()
    item = {"id": iso2, "level": "country", "country": iso2.lower(), "parent": None, "name": name,
            "codes": {"iso3": r["ISO3166-1-Alpha-3"], "m49": r["M49"]}}
    if r.get("is_independent") and r["is_independent"] != "Yes":
        item["codes"]["status"] = r["is_independent"]
    places.append(item)
# Kosovo has no ISO 3166-1 code; XK is the code the EU, the IMF and most passport data use.
places.append({"id": "XK", "level": "country", "country": "xk", "parent": None, "name": "Kosovo", "wikidata": "Q1246",
               "codes": {"status": "user-assigned code XK (not ISO 3166-1)"}})
places.sort(key=lambda p: p["id"])
head = ("# Every country and territory with an ISO 3166-1 code, from the country-codes dataset (ODC-PDDL)\n"
        "# by scripts/countries.py. The US is in us.yaml.\n")
(ROOT / "places/world.yaml").write_text(head + yaml.safe_dump({"places": places}, sort_keys=False, allow_unicode=True, width=120))
print(len(places), "countries and territories")
