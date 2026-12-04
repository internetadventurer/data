# Working in this repository

The open place data behind Internet Adventurer. See README.md for the folders.

## Rules

- **Every value has a source**, and `status` is `read` only when you opened the page and it shows the value. Null when
  unknown; never guess. Follow `research/PROMPT.md` for research and `docs/authorities.md` for authorities.
- **Never edit a merged run's values.** Add a new run; the most recently checked value wins.
- **Licences:** a host whose `mode` in `sources.yaml` is `link` can't be a source. Add a new publisher there with its
  licence before citing it.
- **Before you commit:** `mise run check` (`ia-data check`, `ia-data build`, `pytest`, `ruff`, in that order: a test checks
  `dist/` is current), and commit `dist/` with the change. A push to `main` is refused unless it passed on that tree.
- **Annotate files** with `@purpose` and `@why` at the top (YAML comments, Python docstrings).
- **Writing:** plain words, short sentences.
