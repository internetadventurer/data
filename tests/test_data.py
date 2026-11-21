"""The repository's own data passes every rule, and the release is built from it."""

import json

from ia_data.check import build, check
from ia_data.load import ROOT, load


def test_the_data_has_no_errors():
    repo = load()
    check(repo)
    assert [str(p) for p in repo.errors] == []


def test_dist_is_up_to_date():
    release = build(load())
    on_disk = json.loads((ROOT / "dist/ia-research.json").read_text())
    assert on_disk["version"] == release["version"], "run `uv run ia-data build` and commit dist/"


def test_every_profile_weighs_groups_that_exist_and_scores_something():
    repo = load()
    scored = {c.group for c in repo.criteria.values() if c.better}
    for p in repo.profiles.values():
        assert set(p.weights) & scored, f"{p.id} weighs no scored group"
