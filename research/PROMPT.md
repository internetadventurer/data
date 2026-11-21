# Research prompt: fill a batch of place facts

Give this file, and a queue batch, to a research agent (or follow it yourself). It is how every `agent` run in `runs/`
was made, so anyone can repeat or check one.

## Input

A queue batch from `uv run ia-data queue …`: the criteria (each with its unit, which way is better and the sources to
try first) and the items, one place and criterion each, with why it is listed (`missing`, `found` or `overdue`).

## What to do, for each item

1. **Find the page that states the value.** Prefer the body that sets or measures it: the government, the statistics
   office, the regulator, UNESCO, the park service. An aggregator (Tax Foundation, Wikipedia, a law firm's overview) is a
   fallback: say so in `note`.
2. **Open the page and read the value there.** Only then is `status` `read`. If you only saw it in a search snippet, a
   summary or a page that cites another, it is `found`.
3. **Write the value in the criterion's unit.** A number for `read: number`, a list for `read: count`, a short text for
   `presence` (the scheme's name, or words that start with "None" when the page says there is none).
4. **Say what date the value describes** in `as_of` (the tax year, the survey year, the page's update date).
5. **If you can't find it, leave it null** with a `note` saying where you looked. Never guess, never fill a pattern,
   never copy a neighbour's value. Null is useful: it tells the next person where the gap is.
6. **Don't take values from a `link` source** (see `sources.yaml`: Numbeo, Walk Score, Nomads.com, Google). Their terms
   don't allow it. If the only source is one of those, leave it null and say so.

## Output

A run file (start one with `uv run ia-data new-run <id> --by agent:<name> --method agent --from batch.json`):

```json
{
  "format": "ia-research/1", "id": "us-metro-commute", "title": "US metros: average commute",
  "by": "agent:claude", "method": "agent", "prompt": "research/PROMPT.md", "date": "2026-11-21",
  "notes": "What you covered, and anything a reviewer should check first.",
  "values": {
    "msa-12060": { "avg_commute_minutes": { "value": 31.2, "as_of": "2024",
      "source": { "url": "https://data.census.gov/…", "publisher": "U.S. Census Bureau (ACS 1-year)",
                  "status": "read", "checked": "2026-11-21" } } }
  }
}
```

Then `uv run ia-data check` until it shows no errors, and open a pull request. The template asks what you covered and
what you couldn't find.

## Authorities

For `authorities/`, follow `docs/authorities.md`: every authority, responsibility, rate and district names an official
page you opened, `checked` is the day you read it, and a phone number, address or rate goes in only if a page shows it.
