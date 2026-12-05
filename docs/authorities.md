# Authorities data: the format

The canonical list of who governs and regulates what, for people and companies, at every level from the world down to
a district. Published as open data under CC BY 4.0. One JSON file per jurisdiction (`<jurisdiction id>.json`), plus
`associations.json` for recognized sport and activity bodies. The server loads every file into the database on deploy
(`server/features/authorities.ts`); the pages, the API and the export read the database.

## Rules for every entry

- **Sources:** every authority, responsibility, rate and district names at least one source: an official government
  page, a statute, or the body's own website. News and directories count only to find the official page, never as the
  source.
- **No guessing:** a phone number, email, address or rate goes in only if a source shows it. Leave a field out rather
  than fill it from memory or pattern ("info@…").
- **Checked:** `checked` is the date the source was read (YYYY-MM-DD).
- **Ids:** lowercase slugs, globally unique, prefixed by jurisdiction: `us-irs`, `us-fl-dhsmv`, `us-fl-indian-river-property-appraiser`,
  `es-dgt`, `es-ct-mossos`. Jurisdiction ids: `intl`, `us`, `us-fl`, `us-fl-indian-river`, `us-fl-vero-beach`, `us-ca`,
  `us-ca-san-francisco`, `es`, `es-ct`, `es-ct-barcelona-province`, `es-ct-barcelones`, `es-ct-amb`, `es-ct-barcelona`.
- **Wikidata:** add the item id (`Q…`) for a jurisdiction or authority when you find it; it links the entry to the place
  reference and to the rest of the open web.

## The file

```json
{
  "jurisdiction": { "id": "us-fl-vero-beach", "name": "City of Vero Beach", "level": "municipality", "cc": "US",
    "parent": "us-fl-indian-river", "wikidata": "Q984606", "admin_name": "City", "summary": "…", "website": "https://…" },
  "levels": [ { "level": "county", "name": "County", "count": 67, "notes": "…" } ],
  "legal_framework": [
    { "title": "Constitution of the State of Florida", "kind": "constitution", "url": "https://…", "summary": "…", "topics": [] }
  ],
  "authorities": [
    { "id": "us-fl-vero-beach-city-clerk", "name": "Office of the City Clerk", "local_name": null,
      "kind": "agency", "level": "municipality", "jurisdiction": "us-fl-vero-beach", "parent": "us-fl-vero-beach-city",
      "wikidata": null, "website": "https://…", "summary": "…",
      "contact": { "phone": "+1 772 …", "email": "…", "address": "…", "hours": "…", "contact_url": "https://…" },
      "digital": [ { "name": "Online permits", "kind": "portal", "url": "https://…", "notes": "…" } ],
      "sources": [ { "url": "https://…", "title": "…" } ], "checked": "2026-11-19" }
  ],
  "responsibilities": [
    { "authority": "us-fl-dhsmv", "topic": "driver_license", "audience": ["person"],
      "what": "Issues Florida driver licenses and ID cards.", "how": "New residents must get one within 30 days…",
      "url": "https://…", "fees": "…", "sources": [ { "url": "…", "title": "…" } ], "checked": "2026-11-19" }
  ],
  "rates": [
    { "authority": "us-fl-dor", "topic": "sales_tax", "name": "State sales and use tax", "value": 6, "unit": "percent",
      "applies_to": "Most retail sales", "period": "2026", "url": "https://…", "notes": "…", "checked": "2026-11-19" }
  ],
  "districts": [
    { "id": "us-fl-indian-river-mosquito", "name": "Indian River Mosquito Control District", "kind": "mosquito",
      "authority": "us-fl-indian-river-mosquito-control", "covers": "whole" , "notes": "…",
      "lookup_url": "https://…", "sources": [ … ], "checked": "2026-11-19" }
  ]
}
```

`covers` is `whole` (the district covers the whole jurisdiction), `part` (only some of it: give `lookup_url`, the
official address or parcel lookup that says which district a place is in) or a list of jurisdiction ids.

## Vocabularies

**level:** `supranational`, `national`, `state` (a US state, a Spanish autonomous community, any first-level division),
`province`, `county` (comarca, district…), `metropolitan`, `municipality`, `district` (city district, neighborhood
council), `special_district`, `international`.

**kind:** `legislature`, `executive` (a government, a mayor's office), `agency`, `regulator`, `court`, `registry`,
`tax_authority`, `police`, `fire`, `utility` (public), `provider` (private or co-op utility, internet), `district`,
`elected_office` (a sheriff, a tax collector, a property appraiser), `association` (recognized federation or club),
`ombudsman`.

**topic** (use these; add a new one only when nothing fits, and say so in `notes`):

| Group | Topics |
| --- | --- |
| Identity and civil | `birth_records`, `death_records`, `marriage`, `id_card`, `passport`, `name_change`, `immigration_visas`, `voter_registration`, `elections`, `census` |
| Tax | `income_tax`, `corporate_tax`, `sales_tax`, `vat`, `property_tax`, `property_appraisal`, `payroll_tax`, `customs`, `tourist_tax`, `vehicle_tax` |
| Business | `company_registration`, `business_license`, `trade_name`, `professional_license`, `securities`, `banking`, `insurance`, `consumer_protection`, `competition`, `data_protection`, `employment`, `workplace_safety`, `trademarks_patents` |
| Property and building | `land_records`, `building_permit`, `zoning`, `code_enforcement`, `short_term_rental` |
| Driving and transport | `driver_license`, `vehicle_registration`, `traffic`, `public_transit`, `roads`, `parking` |
| Water | `boat_registration`, `boater_license`, `maritime_safety`, `fishing_license`, `ports` |
| Air | `pilot_license`, `aircraft_registration`, `drone`, `airspace`, `airports` |
| Arms and hunting | `firearm_license`, `firearm_purchase`, `hunting_license` |
| Communications | `spectrum_license`, `broadcast`, `amateur_radio`, `telecom` |
| Utilities | `electricity`, `water`, `sewer`, `gas`, `trash`, `internet`, `postal` |
| Safety and justice | `police`, `fire`, `emergency`, `emergency_management`, `courts`, `legal_aid`, `prosecution` |
| Health and environment | `public_health`, `medical_license`, `food_safety`, `environmental_permits`, `wildlife`, `parks` |
| Education | `schools`, `higher_education` |
| Activities | `paragliding`, `hang_gliding`, `skydiving`, `climbing`, `mountaineering`, `sailing`, `diving`, `surfing`, `cycling`, `hiking`, `skiing`, `motorsport`, `shooting_sport` |
| Open government | `open_data`, `statistics`, `public_records`, `ombudsman` |

**unit** for rates: `percent`, `mills` (per 1,000 of taxable value), `per_1000`, `usd`, `eur`, `usd_per_year`, `eur_per_year`.
