@AGENTS.md

## Claude Code

- Hooks (`.claude/hooks/`): a push to `main` needs `mise run check` (check, build, pytest, ruff) passed on that exact
  tree; a merged run in `runs/` can't be edited; secrets are refused in files. `dist/` is generated: never edit it.
- Subagents: `researcher` (Sonnet, writes a new run from official sources), `source-checker` (Sonnet, re-opens a sample
  of `read` values it did not write), `Explore` (Haiku, read-only lookups).
- Skill: `research-run` (plan, research, check, validate, release); run it by name, it never starts itself.
- Workers: `ops-security` (Opus, read-only review of supply chain, secrets and the harness) and `ai-engineering`
  (Sonnet, reviews the research prompts and agents). Workers never call workers; the main session orchestrates.
- Hooks also lint each edited Python file, run `ruff` and `ia-data check` before Claude stops, and re-read the core rules
  after compaction. Run `mise run setup` once per clone so a plain `git push` is checked too.

## Compact instructions

Keep: the batch being researched, run file paths written so far, check output that failed, and what is left to do.
