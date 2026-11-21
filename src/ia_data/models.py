"""The shape of the research data, checked by pydantic.

Five kinds of file, each with one model:

- groups and criteria (``criteria/*.yaml``): what we compare places on, in which unit, which way is better and how long a
  value stays fresh;
- places (``places/*.yaml``): every place a value can be about, at one of six levels, with its parent and identifiers;
- sources (``sources.yaml``): publishers we cite, with their licence and what that licence lets us do;
- profiles (``profiles/*.yaml``): named sets of weights that rank places; computed, never picked by hand;
- runs (``runs/**/*.json``): one research batch, by a person, a script or an agent. Each value names its source, says
  whether the page was opened and showed it (``read``) or the evidence is weaker (``found``), and when it was checked.

Null means unknown. It is never scored and never turned into a guess.
"""

from __future__ import annotations

import datetime as dt
import re
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator, model_validator

FORMAT = "ia-research/1"

LEVELS = ("country", "region", "metro", "city", "neighbourhood", "place")
Level = Literal["country", "region", "metro", "city", "neighbourhood", "place"]

#: How long a value stays fresh, in days. ``frozen`` sources never change (a final edition).
FRESHNESS: dict[str, int | None] = {
    "statistic": 365,
    "tax-rate": 365,
    "fee": 182,
    "rule": 365,
    "ranking": 365,
    "count": 365,
    "climate": 3650,
    "frozen": None,
}
Freshness = Literal["statistic", "tax-rate", "fee", "rule", "ranking", "count", "climate", "frozen"]

Id = Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9_-]*$", max_length=64)]
#: A place id: ISO 3166-1 alpha-2 (``FR``), ISO 3166-2 (``US-CA``), ``msa-<CBSA>`` for a US metro, or a Wikidata item.
PLACE_ID = re.compile(r"^([A-Z]{2}(-[A-Z0-9]{1,3})?|msa-\d{5}|Q\d+)$")


def _day(v: Any) -> dt.date:
    if isinstance(v, dt.date):
        return v
    if not isinstance(v, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
        raise ValueError("must be a date, YYYY-MM-DD")
    return dt.date.fromisoformat(v)


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Group(Strict):
    id: Id
    label: str
    description: str


class FromClaims(Strict):
    """The value comes from the app's automated sources (Wikidata, the World Bank…), not from a research run."""

    claims: Annotated[str, Field(pattern=r"^[a-z0-9_.]+$")]
    #: For a claim whose value is an object (a ranking: rank, score), the field to read.
    field: str | None = None
    #: The levels the claim covers; at the criterion's other levels the value is researched. Empty: every level.
    levels: list[Level] = []


class Criterion(Strict):
    id: Annotated[str, Field(pattern=r"^[a-z0-9_]+$", max_length=64)]
    label: str
    description: str
    group: Id
    #: Who a criterion is for when ranking: living there as a person, running a company there, or both.
    lens: Literal["person", "company", "both"] = "person"
    #: ISO 3166-1 alpha-2 codes, lower case, or ``["*"]`` for every country.
    countries: list[Annotated[str, Field(pattern=r"^([a-z]{2}|\*)$")]] = Field(min_length=1)
    levels: list[Level] = Field(min_length=1)
    unit: str
    #: Which way is better when ranking. ``None``: shown, never scored.
    better: Literal["lower", "higher"] | None = None
    #: How a value becomes a number: the value itself, the length of a list, or 0/1 for none/some.
    read: Literal["number", "count", "presence"] | None = None
    #: Where the rate or rule is set, for tax and legal criteria.
    set_by: Literal["country", "region", "city"] | None = None
    freshness: Freshness = "statistic"
    #: Places below the levels listed may use the value of the place above them (a country's life expectancy for
    #: its cities), shown as the parent's value and never as their own.
    inherit: bool = False
    #: The open sources a researcher should try first.
    suggested_sources: list[str] = []
    #: Set when the app fills the value from its own automated claims; runs must not set it.
    from_: FromClaims | None = Field(default=None, alias="from")

    model_config = ConfigDict(extra="forbid", frozen=True, populate_by_name=True)

    @model_validator(mode="after")
    def _scored(self) -> Criterion:
        if (self.better is None) != (self.read is None):
            raise ValueError("a scored criterion needs both `better` and `read`; a shown-only one needs neither")
        return self

    def from_claims(self, level: str) -> bool:
        """True when the app fills this criterion at this level from its own claims."""
        return bool(self.from_) and (not self.from_.levels or level in self.from_.levels)

    def applies(self, place: Place) -> bool:
        return place.level in self.levels and ("*" in self.countries or place.country in self.countries)


class Place(Strict):
    id: str
    level: Level
    #: Lower-case ISO 3166-1 alpha-2 of the country the place is in.
    country: Annotated[str, Field(pattern=r"^[a-z]{2}$")]
    parent: str | None
    name: str
    wikidata: Annotated[str, Field(pattern=r"^Q\d+$")] | None = None
    #: Other identifiers: ``cbsa``, ``fips``, ``geonames``, ``wof``, ``osm_relation``…
    codes: dict[str, str] = {}
    #: For a metro across borders: the regions it spans, principal first.
    regions: list[str] = []

    @field_validator("id")
    @classmethod
    def _id(cls, v: str) -> str:
        if not PLACE_ID.match(v):
            raise ValueError("a place id is ISO 3166-1 (FR), ISO 3166-2 (US-CA), msa-<CBSA code> or a Wikidata item (Q90)")
        return v


class Source(Strict):
    id: Id
    name: str
    url: HttpUrl
    #: Hosts whose pages count as this source (``taxfoundation.org``).
    hosts: list[str] = Field(min_length=1)
    #: ``official``: the body that sets or measures it; ``aggregator``: a republisher, a fallback.
    kind: Literal["official", "aggregator", "research", "community"]
    licence: str
    #: ``store``: values may be kept and republished; ``aggregate``: rank, year and score only, with a link;
    #: ``link``: never copy values, link out only.
    mode: Literal["store", "aggregate", "link"]
    attribution: str | None = None


class Profile(Strict):
    id: Id
    label: str
    description: str
    lens: Literal["person", "company", "both"] = "person"
    #: The levels this profile ranks, each compared only with places of the same level in the same country (or the
    #: world, for countries).
    levels: list[Level] = Field(min_length=1)
    #: 0 to 5 per group; 0 leaves a group out. A group's weight is shared among its scored criteria.
    weights: dict[str, Annotated[int, Field(ge=0, le=5)]]


class SourceRef(Strict):
    url: HttpUrl
    publisher: str | None = None
    status: Literal["read", "found"]
    checked: dt.date

    @field_validator("checked", mode="before")
    @classmethod
    def _checked(cls, v: Any) -> dt.date:
        return _day(v)


class Value(Strict):
    value: float | int | str | bool | list[Any] | dict[str, Any] | None
    unit: str | None = None
    #: The date or period the value describes, as the source gives it (``2026-01-01``, ``2025``, ``2024-25``).
    as_of: str | None = None
    note: str | None = None
    source: SourceRef | None = None
    #: A person's handle when someone other than the run's author checked it.
    reviewed_by: str | None = None

    @model_validator(mode="after")
    def _sourced(self) -> Value:
        if self.value is not None and self.source is None:
            raise ValueError("a value needs a source")
        return self


class Run(Strict):
    format: Literal["ia-research/1"]
    id: Id
    title: str
    #: Who ran it: a handle (``@dustin``), a script (``script:import-alyrova``) or an agent (``agent:claude``).
    by: str
    method: Literal["manual", "script", "agent", "import"]
    #: For an agent run: the prompt file it followed, so anyone can repeat it.
    prompt: str | None = None
    date: dt.date
    notes: str | None = None
    values: dict[str, dict[str, Value]]

    @field_validator("date", mode="before")
    @classmethod
    def _date(cls, v: Any) -> dt.date:
        return _day(v)


class RelationSource(Strict):
    url: HttpUrl
    publisher: str
    licence: str
    #: The date the data describes (the publisher's "last updated").
    as_of: dt.date
    checked: dt.date

    @field_validator("as_of", "checked", mode="before")
    @classmethod
    def _days(cls, v: Any) -> dt.date:
        return _day(v)


class Relation(Strict):
    """Facts about a pair of places, from one to the other: what a citizen of one needs to visit the other."""

    format: Literal["ia-relations/1"]
    id: Id
    title: str
    description: str
    #: The kind of place on each side (country for passports).
    origin_level: Level
    destination_level: Level
    source: RelationSource
    #: origin id -> destination id -> the fact, an object whose fields the description explains.
    values: dict[str, dict[str, dict[str, Any]]]
