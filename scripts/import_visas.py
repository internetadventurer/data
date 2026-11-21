"""Write relations/visa.json: what a passport holder needs to visit each country, from the Passport Index data.

@purpose  The "where you can move from here" relation: visa-free (and for how many days), visa on arrival,
          electronic authorisation, e-visa, visa required or no admission, for 199 passports and destinations.
@why      Moving starts with being allowed in. The dataset is MIT-licensed, scraped from passportindex.org and updated
          by hand by its maintainer; re-run this when it updates and say which date it describes.

    curl -sSo /tmp/pi2.csv https://raw.githubusercontent.com/imorte/passport-index-data/main/passport-index-tidy-iso2.csv
    uv run python scripts/import_visas.py --csv /tmp/pi2.csv --as-of 2026-02-17
"""

import argparse
import csv
import datetime as dt
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument("--csv", required=True)
ap.add_argument("--as-of", required=True, help="the dataset's 'last updated' date")
a = ap.parse_args()
values: dict[str, dict[str, dict]] = {}
for r in csv.DictReader(Path(a.csv).read_text(encoding="utf-8").splitlines()):
    o, d, req = r["Passport"].strip().upper(), r["Destination"].strip().upper(), r["Requirement"].strip().lower()
    if req == "-1" or o == d:
        continue
    fact = {"requirement": "visa free", "days": int(req)} if req.isdigit() else {"requirement": req}
    values.setdefault(o, {})[d] = fact
rel = {
    "format": "ia-relations/1", "id": "visa", "title": "What a passport needs to visit",
    "description": ("For a passport (origin) and a country (destination): `requirement` is visa free, visa on arrival, "
                    "eta (electronic travel authorisation), e-visa, visa required or no admission; `days` is how long a "
                    "visa-free stay may last, where known. For short visits only: living or working there takes a "
                    "residence permit."),
    "origin_level": "country", "destination_level": "country",
    "source": {"url": "https://github.com/imorte/passport-index-data", "publisher": "Passport Index data (from passportindex.org)",
               "licence": "MIT", "as_of": a.as_of, "checked": dt.date.today().isoformat()},
    "values": dict(sorted(values.items())),
}
(ROOT / "relations/visa.json").write_text(json.dumps(rel, ensure_ascii=False, separators=(",", ":")) + "\n")
print(len(values), "passports,", sum(len(v) for v in values.values()), "pairs")
