"""The rules a contribution must meet, each shown failing on a small made-up repository."""

import datetime as dt
import json
from pathlib import Path

import yaml

from ia_data.check import build, check, current
from ia_data.load import load

TODAY = dt.date(2026, 11, 21)


def repo_with(tmp: Path, values: dict, *, criteria=None, sources=None):
    (tmp / "criteria").mkdir()
    (tmp / "places").mkdir()
    (tmp / "runs").mkdir()
    (tmp / "profiles").mkdir()
    (tmp / "criteria/c.yaml").write_text(yaml.safe_dump({
        "groups": [{"id": "cost", "label": "Cost", "description": "Prices."}],
        "criteria": criteria or [{"id": "rent", "label": "Rent", "description": "Median rent.", "group": "cost",
                                  "countries": ["us"], "levels": ["region"], "unit": "USD", "better": "lower",
                                  "read": "number", "freshness": "statistic"}]}))
    (tmp / "places/p.yaml").write_text(yaml.safe_dump({"places": [
        {"id": "US", "level": "country", "country": "us", "parent": None, "name": "United States"},
        {"id": "US-FL", "level": "region", "country": "us", "parent": "US", "name": "Florida"}]}))
    (tmp / "sources.yaml").write_text(yaml.safe_dump({"sources": sources or [
        {"id": "census", "name": "Census", "url": "https://www.census.gov", "hosts": ["census.gov"], "kind": "official",
         "licence": "public domain", "mode": "store"},
        {"id": "numbeo", "name": "Numbeo", "url": "https://www.numbeo.com", "hosts": ["numbeo.com"], "kind": "aggregator",
         "licence": "no copying", "mode": "link"}]}))
    for i, (date, vals) in enumerate(values.items()):
        run = {"format": "ia-research/1", "id": f"r{i}", "title": "t", "by": "@me", "method": "manual", "date": date, "values": vals}
        (tmp / f"runs/{date}-r{i}.json").write_text(json.dumps(run))
    repo = load(tmp)
    check(repo, TODAY)
    return repo


def v(value, url="https://www.census.gov/x", checked="2026-11-01", status="read"):
    return {"value": value, "source": {"url": url, "status": status, "checked": checked}}


def errors(repo):
    return [p.message for p in repo.errors]


def test_a_good_value_passes(tmp_path):
    assert errors(repo_with(tmp_path, {"2026-11-01": {"US-FL": {"rent": v(1500)}}})) == []


def test_a_value_needs_a_source(tmp_path):
    repo = repo_with(tmp_path, {"2026-11-01": {"US-FL": {"rent": {"value": 1500}}}})
    assert any("needs a source" in e for e in errors(repo))


def test_a_scored_number_must_be_a_number(tmp_path):
    repo = repo_with(tmp_path, {"2026-11-01": {"US-FL": {"rent": v("about 1500")}}})
    assert any("must be a number" in e for e in errors(repo))


def test_link_only_sources_are_refused(tmp_path):
    repo = repo_with(tmp_path, {"2026-11-01": {"US-FL": {"rent": v(1500, url="https://www.numbeo.com/cost")}}})
    assert any("link only" in e for e in errors(repo))


def test_unknown_places_and_criteria_are_refused(tmp_path):
    repo = repo_with(tmp_path, {"2026-11-01": {"US-XX": {"rent": v(1)}, "US-FL": {"nope": v(1)}}})
    msgs = errors(repo)
    assert any("US-XX isn't a listed place" in e for e in msgs) and any("no such criterion" in e for e in msgs)


def test_a_criterion_only_applies_at_its_levels(tmp_path):
    repo = repo_with(tmp_path, {"2026-11-01": {"US": {"rent": v(1500)}}})
    assert any("not a country" in e for e in errors(repo))


def test_the_future_is_refused(tmp_path):
    repo = repo_with(tmp_path, {"2026-11-01": {"US-FL": {"rent": v(1500, checked="2027-01-01")}}})
    assert any("future" in e for e in errors(repo))


def test_claims_criteria_cant_be_researched(tmp_path):
    crit = [{"id": "life", "label": "Life", "description": "d", "group": "cost", "countries": ["*"], "levels": ["region"],
             "unit": "years", "freshness": "statistic", "from": {"claims": "life_expectancy"}}]
    repo = repo_with(tmp_path, {"2026-11-01": {"US-FL": {"life": v(80)}}}, criteria=crit)
    assert any("comes from the app" in e for e in errors(repo))


def test_the_latest_check_wins_and_keeps_history(tmp_path):
    repo = repo_with(tmp_path, {"2026-10-01": {"US-FL": {"rent": v(1400, checked="2026-10-01")}},
                                "2026-11-01": {"US-FL": {"rent": v(1500, checked="2026-11-01")}}})
    cur = current(repo)[("US-FL", "rent")]
    assert cur.value.value == 1500 and cur.older == 1
    assert cur.next_check == dt.date(2027, 11, 1)
    release = build(repo, TODAY)
    assert release["values"]["US-FL"]["rent"]["value"] == 1500
    assert release["coverage"][0] == {"criterion": "rent", "level": "region", "places": 1, "read": 1, "found": 0, "missing": 0}


def test_null_is_missing_not_zero(tmp_path):
    repo = repo_with(tmp_path, {"2026-11-01": {"US-FL": {"rent": {"value": None, "note": "Not found."}}}})
    release = build(repo, TODAY)
    assert "US-FL" not in release["values"] and release["coverage"][0]["missing"] == 1
