@AGENTS.md

## Claude Code

- **Skills hold the knowledge** (plugin `ia`, shared with the main repository): `ia:legal` for licences and sources'
  terms, `ia:ai-engineering` for the research agents and their prompts, `ia:security` for supply chain and secrets,
  `ia:content` for docs. Repo workflow: `research-run` (plan, research, check, release; runs only when asked).
- **Subagents:** `run-researcher` (Sonnet, writes a new run from official sources; can write only `runs/` and
  `research/notes/`), `source-checker` (Sonnet, re-opens a sample of `read` values it did not write). From the plugin:
  `ia:code-reviewer`, `ia:security-auditor`, `ia:researcher`, `ia:test-writer`, `ia:business-reviewer`. Use the built-in
  `Explore` for lookups. Workers never call workers.
- **Learn as you go:** this repository's own research rules live in `research/PROMPT.md`: fix them here. When a run
  teaches something a shared skill lacks, end your report with a "Skill change" note (skill, the line, its source); the
  change is made in the main repository (`plugins/ia/`, see `ia:skill-upkeep`).
- **Hooks:** a push to `main` needs `mise run check` (check, build, pytest, ruff) passed on that exact tree (also
  `.githooks/pre-push`; run `mise run setup` once per clone); a merged run in `runs/` can't be edited; secrets are
  refused; `ruff` and `ia-data check` run before Claude stops. `dist/` is generated: never edit it.

## Compact instructions

Keep: the batch being researched, run file paths written so far, check output that failed, and what is left to do.
