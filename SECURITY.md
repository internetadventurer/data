# Security

This repository holds open place data (CC0) and the Python code that checks and builds it (MIT). It holds no member data
and no secrets. Internet Adventurer is a personal project of Dustin Whittle, with no guarantees.

## Reporting a problem

Report a vulnerability privately: use **Report a vulnerability** on this repository's Security tab (GitHub private
vulnerability reporting), or email privacy@internetadventurer.com with "security" in the subject. Please don't open a public issue.

- We acknowledge within 7 days and aim to fix within 90 days, then publish an advisory that credits you, if you'd like.
- In scope: this repository's code, the build and release (`dist/`), the check gates (`.githooks/`, `.claude/hooks/`),
  and a source or value that could mislead people in a harmful way.
- Good-faith research that avoids privacy violations and service disruption is welcome; we won't take legal action over it.

A wrong or outdated fact is not a vulnerability: open an issue or a pull request with a new run.

## How the repository is protected

- Every push to `main` must pass `mise run check` on that exact tree (`.githooks/pre-push`, and a Claude Code hook).
- Dependencies are locked (`uv.lock`), tools pinned (`mise.toml`), workflow actions pinned by SHA, updates wait three days
  except security fixes (`.github/renovate.json5`).
- Agents that read web pages can write only run files, can't run shell commands and can't push.

## Accepted risks

- GitHub Actions is paused, so checks run on the maintainer's machine, not on GitHub. The pre-push hook is the gate.
