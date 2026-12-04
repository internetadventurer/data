---
name: research-run
description: Run a research batch end to end - plan the batch, research it from official sources, independently check it, commit and release. Use for refreshing or extending places, profiles or authorities.
disable-model-invocation: true
---
# Research run

1. **Plan.** `uv run ia-data report` shows coverage and what is due. Pick the batch (a state, a topic group). Split large
   batches by state so `researcher` subagents can run in parallel (at most 4 at once, to respect usage limits).
2. **Research.** One `researcher` subagent per piece. Each writes a new file under `runs/`.
3. **Check independently.** One `source-checker` subagent per new run. Correct every MISMATCH in the run (or lower it to
   `found`/null) before going on.
4. **Validate.** `mise run check` (check, build, pytest, ruff; records the tree for the push hook). Commit `runs/` and
   `dist/` together: the message says the batch and the counts.
5. **Release.** `git push origin main`. Then in the monorepo, `mise run opendata:pull` and ship it with the monorepo's
   `ship` skill.
