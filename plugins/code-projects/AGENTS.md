# Code Projects maintenance

Read [repository guidance](../../AGENTS.md) first. This plugin ships four skills for setting up and running a Claude Code project. It has no hooks, subagents, runtime scripts, model mapping or SDLC dependency; `tests/` holds the context-profile fixtures (lean and full layout, with the existing-layout, override and conflict cases built from them), the reference route check the skills describe (no skill runs it at runtime) and the simulated `transfer` pickup proof (`test_transfer_proof.py`).

| Skill | Use | Source (2026-12-17) |
|---|---|---|
| `instructions` | Standing project instructions: intent, threads, lanes, reviews, CI, parallel work, questions, models | `code-projects-0.2.0/skills/instructions`; sections 3, 8, 9, 13 and 14 moved whole to `references/` for the size limit; section 15 (status page) added here, detail in `references/status-page.md`; one precedence line (a repository's own process such as `sdlc` wins) |
| `memory` | Where each fact a thread learns lives, and an end-of-thread audit | `code-projects-0.2.0/skills/memory`; the optional milestone review (`references/milestone-review.md`) added here |
| `context` | Entry files and routing, the knowledge stack, and a route test | `code-projects-0.2.0/skills/context` |
| `transfer` | Package a project to move it to local Claude Code, Codex, another account or a fresh session: inventory, mirror into the repository, pickup prompt, proof | written here (2026-12-19); `references/targets.md` per target, `references/pickup-prompt.md`; `tests/test_transfer_proof.py` is a local simulated proof that reads the pickup template's own fields (T-1148) and runs the SHA-guarded checkout chain it reads from `pickup-prompt.md` in a clean shell, with remote, branch and SHA filled as single-quoted words, the SHA accepted bare or quoted (T-1152, T-1157, T-1159, T-1161), not a live two-account transfer |

- Each description carries a use-when clause and a NOT clause naming the neighbour that owns the overlap: `dev-tools:claude-code-projects` (cloud sessions), `sdlc:handoff` (a task brief, not a project move), `context:context-system` (the general context method), `sdlc` (lanes, reviewers, models), `dev-tools:app-as-cli` (command API), `design:ui-frameworks` (UI kits). Keep them when the text changes.
- `skills/instructions/references/owner-threads.md` holds the owner threads and local verification. Its last part quotes rules of `SKILL.md` sections 4, 5 and 12: when one of those changes, change its row there too (T-1308).
- `skills/instructions/references/agent-work.md` holds the rules, templates and examples for briefs, results and failures. One home per rule across the four skills: the conditions for a second writer, the independent review and the protected checks are worded in `SKILL.md` sections 4 to 6, when to start fresh in `memory`, and the others link there (T-1309).
- The skills name each other as `code-projects:<skill>`; keep the names.
- Follow [skill independence](../../docs/references/maintainer-guide.md#skill-independence) for peers in this plugin and in other plugins.
- Keep each `SKILL.md` under the size limit in `scripts/check-packaging.py`; move whole sections into `references/` instead of trimming them.
- Do not ship `.DS_Store`, `__pycache__` or `node_modules`.

For any change, run `python3 scripts/check-packaging.py` from the repository root (identity, skill sizes, descriptions, relative links) and `git diff --check`. A change to `skills/context`, `skills/memory`, `skills/transfer` or `tests/` also runs `python3 -B -m unittest discover -s plugins/code-projects/tests -v`; it is the `check.sh` job `code-projects` (T-1350).
