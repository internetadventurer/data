"""The authorities archive: who governs and regulates what, for people and companies, from the world down to a district.

One file per jurisdiction (``authorities/<jurisdiction id>.json``), in the format of ``docs/authorities.md``. Every
authority, responsibility, rate and district names a source; nothing is filled from memory or pattern.
"""

from __future__ import annotations

import datetime as dt
import re
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, ValidationError, field_validator

LEVELS = ("supranational", "international", "national", "state", "province", "county", "metropolitan", "municipality",
          "district", "special_district")
KINDS = ("legislature", "executive", "agency", "regulator", "court", "registry", "tax_authority", "police", "fire",
         "utility", "provider", "district", "elected_office", "association", "ombudsman")
TOPICS: dict[str, list[str]] = {
    "Identity and civil": ["birth_records", "death_records", "marriage", "id_card", "passport", "name_change",
                           "immigration_visas", "residency", "citizenship", "voter_registration", "elections", "census"],
    "Tax": ["income_tax", "corporate_tax", "sales_tax", "vat", "property_tax", "property_appraisal", "payroll_tax",
            "customs", "tourist_tax", "vehicle_tax"],
    "Business": ["company_registration", "business_license", "trade_name", "professional_license", "securities",
                 "banking", "insurance", "consumer_protection", "competition", "data_protection", "employment",
                 "workplace_safety", "trademarks_patents"],
    "Property and building": ["land_records", "building_permit", "zoning", "code_enforcement", "short_term_rental"],
    "Driving and transport": ["driver_license", "vehicle_registration", "traffic", "public_transit", "roads", "parking"],
    "Water": ["boat_registration", "boater_license", "maritime_safety", "fishing_license", "ports"],
    "Air": ["pilot_license", "aircraft_registration", "drone", "airspace", "airports"],
    "Arms and hunting": ["firearm_license", "firearm_purchase", "hunting_license"],
    "Communications": ["spectrum_license", "broadcast", "amateur_radio", "telecom"],
    "Utilities": ["electricity", "water", "sewer", "gas", "trash", "internet", "postal"],
    "Safety and justice": ["police", "fire", "emergency", "emergency_management", "courts", "legal_aid", "prosecution"],
    "Health and environment": ["public_health", "health_insurance", "medical_license", "food_safety",
                               "environmental_permits", "wildlife", "parks"],
    "Education": ["schools", "higher_education"],
    "Activities": ["paragliding", "hang_gliding", "skydiving", "climbing", "mountaineering", "sailing", "diving",
                   "surfing", "cycling", "hiking", "skiing", "motorsport", "shooting_sport"],
    "Open government": ["open_data", "statistics", "public_records", "ombudsman"],
}
ALL_TOPICS = {t for ts in TOPICS.values() for t in ts}
JID = re.compile(r"^(intl|[a-z]{2}(-[a-z0-9]+)*)$")


class M(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Cite(M):
    url: HttpUrl
    title: str | None = None


def _checked(v: Any) -> dt.date:
    if not isinstance(v, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
        raise ValueError("checked must be a date, YYYY-MM-DD")
    return dt.date.fromisoformat(v)


class Jurisdiction(M):
    id: str
    name: str
    local_name: str | None = None
    level: Literal[*LEVELS]  # type: ignore[valid-type]
    cc: Annotated[str, Field(pattern=r"^[A-Z]{2}$")] | None
    parent: str | None = None
    wikidata: Annotated[str, Field(pattern=r"^Q\d+$")] | None = None
    #: The research place id (``US-FL``, ``ES-CT``) when it differs from what the Wikidata item finds.
    place: str | None = None
    admin_name: str | None = None
    summary: str | None = None
    website: HttpUrl | None = None

    @field_validator("id")
    @classmethod
    def _id(cls, v: str) -> str:
        if not JID.match(v):
            raise ValueError("a jurisdiction id is `intl` or a lower-case slug that starts with the country code (us-fl)")
        return v


class Tier(M):
    level: str
    name: str
    count: int | None = None
    notes: str | None = None


class Law(M):
    title: str
    kind: str
    url: HttpUrl
    summary: str | None = None
    topics: list[str] = []


class Contact(M):
    phone: str | None = None
    email: str | None = None
    address: str | None = None
    hours: str | None = None
    contact_url: HttpUrl | None = None


class Digital(M):
    name: str
    kind: str
    url: HttpUrl
    notes: str | None = None


class Authority(M):
    id: str
    name: str
    local_name: str | None = None
    kind: Literal[*KINDS]  # type: ignore[valid-type]
    level: Literal[*LEVELS]  # type: ignore[valid-type]
    jurisdiction: str
    parent: str | None = None
    wikidata: Annotated[str, Field(pattern=r"^Q\d+$")] | None = None
    website: HttpUrl | None = None
    summary: str | None = None
    contact: Contact | None = None
    digital: list[Digital] = []
    sources: list[Cite] = Field(min_length=1)
    checked: dt.date

    _c = field_validator("checked", mode="before")(lambda cls, v: _checked(v))


class Responsibility(M):
    authority: str
    topic: str
    audience: list[Literal["person", "company"]] = Field(min_length=1)
    what: str
    how: str | None = None
    url: HttpUrl | None = None
    fees: str | None = None
    sources: list[Cite] = Field(min_length=1)
    checked: dt.date

    _c = field_validator("checked", mode="before")(lambda cls, v: _checked(v))


class Rate(M):
    authority: str
    topic: str
    name: str
    value: float | int | None
    unit: str
    applies_to: str | None = None
    period: str | None = None
    url: HttpUrl
    notes: str | None = None
    checked: dt.date

    _c = field_validator("checked", mode="before")(lambda cls, v: _checked(v))


class District(M):
    id: str
    name: str
    kind: str
    authority: str | None = None
    covers: Literal["whole", "part"] | list[str]
    notes: str | None = None
    lookup_url: HttpUrl | None = None
    sources: list[Cite] = Field(min_length=1)
    checked: dt.date

    _c = field_validator("checked", mode="before")(lambda cls, v: _checked(v))


class File(M):
    jurisdiction: Jurisdiction
    levels: list[Tier] = []
    legal_framework: list[Law] = []
    authorities: list[Authority] = []
    responsibilities: list[Responsibility] = []
    rates: list[Rate] = []
    districts: list[District] = []


def check(files: list[tuple[str, dict[str, Any]]], today: dt.date) -> tuple[list[tuple[str, File]], list[tuple[str, str, str]]]:
    """Parse every file and check what ties them together. Returns the files and (severity, file, message) problems."""
    out: list[tuple[str, File]] = []
    problems: list[tuple[str, str, str]] = []
    for name, data in files:
        try:
            out.append((name, File.model_validate(data)))
        except ValidationError as e:
            for err in e.errors()[:50]:
                problems.append(("error", name, f"{'.'.join(str(x) for x in err['loc'])}: {err['msg']}"))
    jids = {f.jurisdiction.id: n for n, f in out}
    aids: dict[str, str] = {}
    for name, f in out:
        stem = name.rsplit("/", 1)[-1].removesuffix(".json")
        if stem not in (f.jurisdiction.id, "associations"):
            problems.append(("error", name, f"the file is named {stem} but holds jurisdiction {f.jurisdiction.id}"))
        if f.jurisdiction.parent and f.jurisdiction.parent not in jids:
            problems.append(("warning", name, f"parent jurisdiction {f.jurisdiction.parent} has no file yet"))
        for a in f.authorities:
            if a.id in aids:
                problems.append(("error", name, f"authority {a.id} is also in {aids[a.id]}"))
            aids[a.id] = name
            if a.checked > today:
                problems.append(("error", name, f"authority {a.id} is checked in the future"))
    for name, f in out:
        for a in f.authorities:
            if a.jurisdiction not in jids:
                problems.append(("error", name, f"authority {a.id} names jurisdiction {a.jurisdiction}, which has no file"))
            if a.parent and a.parent not in aids:
                problems.append(("warning", name, f"authority {a.id} names parent {a.parent}, which isn't listed"))
        for r in [*f.responsibilities, *f.rates]:
            if r.authority not in aids:
                problems.append(("error", name, f"{r.topic}: authority {r.authority} isn't listed in any file"))
            if r.topic not in ALL_TOPICS:
                problems.append(("error", name, f"topic {r.topic} isn't in the vocabulary (docs/authorities.md)"))
        for law in f.legal_framework:
            for t in law.topics:
                if t not in ALL_TOPICS:
                    problems.append(("error", name, f"{law.title}: topic {t} isn't in the vocabulary"))
        for d in f.districts:
            if d.authority and d.authority not in aids:
                problems.append(("error", name, f"district {d.id}: authority {d.authority} isn't listed"))
            if d.covers == "part" and not d.lookup_url:
                problems.append(("error", name, f"district {d.id} covers part of the area, so it needs a lookup_url"))
    return out, problems
