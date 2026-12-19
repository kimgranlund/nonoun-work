# Code Projects maintenance

Read [repository guidance](../../AGENTS.md) first. This plugin ships three skills for setting up and running a Claude Code project. It has no hooks, subagents, runtime scripts, model mapping or SDLC dependency; `tests/` holds the context-profile fixtures (lean and full layout) and the reference route check the skills describe, which no skill runs at runtime.

| Skill | Use | Source (2026-12-17) |
|---|---|---|
| `instructions` | Standing project instructions: intent, threads, lanes, reviews, CI, parallel work, questions, models | `code-projects-0.2.0/skills/instructions`; sections 9, 13 and 14 moved whole to `references/` for the size limit; section 15 (status page) added here, detail in `references/status-page.md`; one precedence line (a repository's own process such as `sdlc` wins) |
| `memory` | Where each fact a thread learns lives, and an end-of-thread audit | `code-projects-0.2.0/skills/memory`; the optional milestone review (`references/milestone-review.md`) added here |
| `context` | Entry files and routing, the knowledge stack, and a route test | `code-projects-0.2.0/skills/context` |

- Each description carries a use-when clause and a NOT clause naming the neighbour that owns the overlap: `dev-tools:claude-code-projects` (cloud sessions), `context:context-system` (the general context method), `sdlc` (lanes, reviewers, models), `dev-tools:app-as-cli` (command API), `design:ui-frameworks` (UI kits). Keep them when the text changes.
- The three skills name each other as `code-projects:<skill>`; keep the names.
- A link to a skill in another plugin is written by name, never as a relative link.
- Keep each `SKILL.md` under the size limit in `scripts/check-packaging.py`; move whole sections into `references/` instead of trimming them.
- Do not ship `.DS_Store`, `__pycache__` or `node_modules`.

For any change, run `python3 scripts/check-packaging.py` from the repository root (identity, skill sizes, descriptions, relative links) and `git diff --check`. A change to `skills/context`, `skills/memory` or `tests/` also runs `python3 -B -m unittest discover -s plugins/code-projects/tests -v`; no `check.sh` job selects it.
