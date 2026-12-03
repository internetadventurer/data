# Contributing

Thank you. Every fact here helps someone decide where to visit, live or start over. Pick the way that fits.

## Fix a value

1. Find it: `grep -rn '"US-FL"' runs/ | grep sales_tax`, or the place page's "Suggest a fact" on the site.
2. Don't edit the old run. Start a new one: `uv run ia-data new-run fix-fl-sales-tax --by @you`.
3. Add the corrected value with its source (`status: read` once you've opened the page and it shows the value).
4. `uv run ia-data check`, then open a pull request. The newer check wins; the old one stays as history.

From the site: a "Suggest a fact" an editor accepts is exported as a run file (Admin › Research › Export) and lands
here the same way.

## Research a batch

```sh
uv run ia-data queue --criterion avg_commute_minutes --level metro --limit 25 > /tmp/batch.json
uv run ia-data new-run us-metro-commute --by @you --from /tmp/batch.json
```

Fill each value following [research/PROMPT.md](research/PROMPT.md) (the same instructions agent runs follow), run the
check, open a pull request. An agent run sets `method: agent` and `prompt: research/PROMPT.md`.

## Add a criterion

Add it to a file in `criteria/` with a label, a plain description, its group, the countries and levels it covers, the
unit, `better` and `read` if it is scored (neither if it is only shown), and a freshness rule. If the app already
gathers it, add `from: {claims: <property>}` instead of researching it. Then research it for at least one level.

## Add a place

Countries come from `scripts/countries.py`. Add states, metro areas and cities to a file in `places/`, with the parent,
the level and every identifier you can find (Wikidata, CBSA, FIPS, GeoNames).

## Add an authority

One file per jurisdiction in `authorities/`, in the format of [docs/authorities.md](docs/authorities.md). Use only
official pages, put in only what a page shows, and set `checked` to the day you read it.

## From the site

Members suggest who handles a topic in a place on internetadventurer.com, with the official page that shows it. An
editor opens the page before accepting. Administrators download the accepted ones from Admin
(`/api/v1/admin/opendata/guide-export`, format `ia-guide-contributions/1`). For each item:

1. Open the source again. If it no longer shows the fact, skip the item.
2. Add the authority (or reuse one that exists) and a responsibility for the topic to the place's jurisdiction file.
3. Cite the item's source, set `checked` to the day you read it, and credit `contributed_by` in the run notes.

## From other projects

Our own research runs and Alyrova's research send values the same way as any run: read on an official page, each with
its source, `status` set as this repository's rules say. Only public facts about places and authorities. Never
anything about a customer, a family, an advisor, a member or any other person. Name the project in the run's `by`.

## Add a profile

A profile in `profiles/` is weights from 0 to 5 per group. Describe who it is for in a sentence. Rankings are computed
from it; never place a place by hand.

## Before you open a pull request

```sh
uv run ia-data check     # 0 errors
uv run ia-data build     # updates dist/; commit it with your change
uv run pytest -q         # the tool's own tests (one checks dist/ matches, so build first)
uv run ruff check        # the tool's code style
```

The pull request template asks what you covered, your sources and what you couldn't find.
