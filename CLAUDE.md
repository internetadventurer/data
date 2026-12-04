@AGENTS.md

## Claude Code

- Hooks (`.claude/hooks/`): a push to `main` needs `mise run check` (check, build, pytest, ruff) passed on that exact
  tree; a merged run in `runs/` can't be edited; secrets are refused in files. `dist/` is generated: never edit it.
- Subagents: `researcher` (Sonnet, writes a new run from official sources), `source-checker` (Sonnet, re-opens a sample
  of `read` values it did not write), `Explore` (Haiku, read-only lookups).
- Skill: `research-run` (plan, research, check, validate, release).
