# Internet Adventurer open data

The facts behind [internetadventurer.com](https://internetadventurer.com)'s place pages, rankings and "who does what"
guides: what each country, state, metro area and city is like, measured the same way everywhere, with every value's
source; who governs and regulates what, from driving and boating licences to company registration; and what a passport
needs to visit each country.

Everything here is a file you can read, check and change. A pull request is how a fact gets in.

| Folder | What it holds |
| --- | --- |
| [`criteria/`](criteria) | What places are compared on: each criterion's unit, which way is better, how long a value stays fresh, and, for facts the app already gathers from open sources, which ones |
| [`places/`](places) | Every place a value can be about: 249 countries and territories, the US states and the largest US metro areas |
| [`runs/`](runs) | Research batches. Each value names its source, says whether the page was opened and showed it (`read`) or the evidence is weaker (`found`), and when it was checked |
| [`profiles/`](profiles) | Named sets of weights that rank places ("a fresh start", "working remotely", "retiring"); computed, never picked by hand |
| [`relations/`](relations) | Facts about a pair of places: what a passport needs to visit each country |
| [`authorities/`](authorities) | Who governs what, one file per jurisdiction, in the format of [`docs/authorities.md`](docs/authorities.md): the US and every state and DC, Spain and Catalonia, and the seed places (Vero Beach, Indian River County, San Francisco, Barcelona) |
| [`sources.yaml`](sources.yaml) | Every publisher a value may cite, with its licence and what that lets us do (store, aggregate or link only) |
| [`research/PROMPT.md`](research/PROMPT.md) | The research instructions every agent run follows, so anyone can repeat one |
| [`dist/`](dist) | The built release the app imports, and the coverage report. Built, never edited |

## Start here

```sh
mise install            # Python and uv, pinned (or install uv yourself)
uv sync                 # the ia-data tool
uv run ia-data check    # every file, every rule
uv run ia-data report   # coverage, and what is due for a check today
```

GitHub Actions is paused for billing, so the pull request check (`.github/workflows/check.yml`) doesn't run for now. Run the
same commands yourself before you commit (see [CONTRIBUTING.md](CONTRIBUTING.md#before-you-open-a-pull-request)).

Then pick a way to help, in [CONTRIBUTING.md](CONTRIBUTING.md): fix a value, research a batch, add a criterion, a place or
an authority.

## How it reaches the site

`uv run ia-data build` checks everything and writes `dist/ia-research.json`. The app's `mise run opendata:pull` (in
[internetadventurer/internetadventurer](https://github.com/internetadventurer/internetadventurer)) copies that file in, and the next deploy loads it: each value becomes a sourced claim on its place page, the rankings
recompute, and the authorities appear under "Who does what". Facts the app gathers itself (Wikidata, the World Bank,
UNESCO lists, published rankings) are defined here with `from:` and read from the app, so a ranking uses every source
we have.

## Rules that keep it trustworthy

- **Every value has a source.** Null means unknown: never scored, never guessed.
- **`read` or `found`, honestly.** `read` means the page was opened and shows the value.
- **Licences decide what is kept.** A value from a `link` source fails the check.
- **Old values stay true to their date.** Each criterion has a freshness rule; an overdue value is a warning and goes back
  on the research queue, never a failed build.
- **Rankings are computed.** A profile is weights; nobody places a place by hand.

## Licence

The data: [CC0 1.0](LICENSE) (no rights reserved), with each value's source cited. Third-party facts keep their
publisher's terms, listed in `sources.yaml`. The tools in `src/` and `scripts/`: MIT ([LICENSE-CODE](LICENSE-CODE)).

Related: [the app](https://github.com/internetadventurer/internetadventurer) ·
[operational how-tos](https://github.com/internetadventurer/internetadventurer/blob/main/ops/docs/README.md)
