---
name: research-run
description: Run a research batch end to end - plan the batch, research it from official sources, independently check it, commit and release. Use for refreshing or extending places, profiles or authorities.
disable-model-invocation: true
---
# Research run

1. **Plan.** `uv run ia-data report` shows coverage and what is due. Pick the batch (a state, a topic group). Split large
   batches by state so `run-researcher` subagents can run in parallel (at most 4 at once, to respect usage limits).
2. **Research.** One `run-researcher` subagent per piece. Each writes a new file under `runs/`.
3. **Check independently.** One `source-checker` subagent per new run. Correct every MISMATCH in the run (or lower it to
   `found`/null) before going on.
4. **Validate.** `mise run check` (check, build, pytest, ruff; records the tree for the push hook). Commit `runs/` and
   `dist/` together: the message says the batch and the counts.
5. **Release.** `git push origin main`. Then switch to a session in the monorepo (`ship` lives there, not here): run
   `mise run opendata:pull` and ship it with its `ship` skill.
6. **Learn.** If the checker's mismatches show a rule `research/PROMPT.md` lacks, fix the prompt in this run's commit;
   for a shared skill, add a "Skill change" note to your report (see CLAUDE.md).
