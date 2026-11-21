"""Read the repository into models. Every problem is collected, with the file it came from, rather than raised on the
first one, so a contributor sees everything to fix in one go."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ValidationError

from .models import Criterion, Group, Place, Profile, Relation, Run, Source

ROOT = Path(__file__).resolve().parents[2]


@dataclass
class Problem:
    file: str
    message: str
    severity: str = "error"  # error | warning

    def __str__(self) -> str:
        return f"{self.severity}: {self.file}: {self.message}"


@dataclass
class Repo:
    root: Path
    groups: dict[str, Group] = field(default_factory=dict)
    criteria: dict[str, Criterion] = field(default_factory=dict)
    places: dict[str, Place] = field(default_factory=dict)
    sources: dict[str, Source] = field(default_factory=dict)
    profiles: dict[str, Profile] = field(default_factory=dict)
    runs: list[tuple[str, Run]] = field(default_factory=list)
    relations: list[tuple[str, Relation]] = field(default_factory=list)
    authorities: list[tuple[str, dict[str, Any]]] = field(default_factory=list)
    problems: list[Problem] = field(default_factory=list)

    def rel(self, p: Path) -> str:
        return str(p.relative_to(self.root))

    def error(self, file: str, message: str) -> None:
        self.problems.append(Problem(file, message))

    def warn(self, file: str, message: str) -> None:
        self.problems.append(Problem(file, message, "warning"))

    @property
    def errors(self) -> list[Problem]:
        return [p for p in self.problems if p.severity == "error"]


def _read(path: Path) -> Any:
    text = path.read_text(encoding="utf-8")
    return json.loads(text) if path.suffix == ".json" else yaml.safe_load(text)


def _models[M: BaseModel](repo: Repo, path: Path, key: str, model: type[M]) -> list[M]:
    try:
        data = _read(path)
    except (OSError, ValueError, yaml.YAMLError) as e:
        repo.error(repo.rel(path), f"can't be read: {e}")
        return []
    items = (data or {}).get(key, [])
    out: list[M] = []
    for i, item in enumerate(items):
        try:
            out.append(model.model_validate(item))
        except ValidationError as e:
            name = item.get("id", f"#{i + 1}") if isinstance(item, dict) else f"#{i + 1}"
            for err in e.errors():
                where = ".".join(str(x) for x in err["loc"]) or "(the entry)"
                repo.error(repo.rel(path), f"{key} {name}: {where}: {err['msg']}")
    return out


def _unique[M: BaseModel](repo: Repo, file: str, into: dict[str, M], items: list[M], what: str) -> None:
    for m in items:
        mid = m.id  # type: ignore[attr-defined]
        if mid in into:
            repo.error(file, f"{what} {mid} is defined twice")
        into[mid] = m


def load(root: Path = ROOT) -> Repo:
    repo = Repo(root)
    for p in sorted((root / "criteria").glob("*.yaml")):
        _unique(repo, repo.rel(p), repo.groups, _models(repo, p, "groups", Group), "group")
        _unique(repo, repo.rel(p), repo.criteria, _models(repo, p, "criteria", Criterion), "criterion")
    for p in sorted((root / "places").glob("*.yaml")):
        _unique(repo, repo.rel(p), repo.places, _models(repo, p, "places", Place), "place")
    if (root / "sources.yaml").exists():
        _unique(repo, "sources.yaml", repo.sources, _models(repo, root / "sources.yaml", "sources", Source), "source")
    for p in sorted((root / "profiles").glob("*.yaml")):
        _unique(repo, repo.rel(p), repo.profiles, _models(repo, p, "profiles", Profile), "profile")
    for p in sorted((root / "runs").rglob("*.json")):
        try:
            repo.runs.append((repo.rel(p), Run.model_validate(_read(p))))
        except (OSError, ValueError) as e:
            if isinstance(e, ValidationError):
                for err in e.errors()[:50]:
                    where = ".".join(str(x) for x in err["loc"])
                    repo.error(repo.rel(p), f"{where}: {err['msg']}")
            else:
                repo.error(repo.rel(p), f"can't be read: {e}")
    for p in sorted((root / "relations").glob("*.json")):
        try:
            repo.relations.append((repo.rel(p), Relation.model_validate(_read(p))))
        except ValidationError as e:
            for err in e.errors()[:20]:
                repo.error(repo.rel(p), f"{'.'.join(str(x) for x in err['loc'])}: {err['msg']}")
        except (OSError, ValueError) as e:
            repo.error(repo.rel(p), f"can't be read: {e}")
    for p in sorted((root / "authorities").glob("*.json")):
        try:
            repo.authorities.append((repo.rel(p), _read(p)))
        except (OSError, ValueError) as e:
            repo.error(repo.rel(p), f"can't be read: {e}")
    return repo
