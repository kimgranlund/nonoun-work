---
id: T-0999
title: "Migrate this repository to typed ICM folder files with migrate-context, after the release that carries T-0996"
type: chore           # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: [T-0996]     # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-11
claimed_by: nonoun-author 2026-12-12
branch: lane/T-0999-t0999
worktree: ../nonoun-work.worktrees/T-0999-t0999
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
This repository uses the typed ICM folder files T-0996 built: no `AGENTS.md` or `CLAUDE.md` remains under `.sdlc/` or `docs/`, and the root `AGENTS.md` routes block declares every subfolder entry file.

## Intent
- Split from T-0996 by maintainer decision 2026-12-11 (release, then migrate): the installed plugin rewrites the old router files on every roadmap, close and land, so the migration runs only after a release carrying T-0996 is installed.
- Start only when the installed sdlc version includes T-0996 (`ls ~/.claude/plugins/cache/nonoun-work/sdlc/` shows it).

## Acceptance criteria
- `onboard.py migrate-context` dry run prints the plan, `--apply` moves every `.sdlc/` and `docs/` pair to the typed files, and a rerun is a no-op.
- `find .sdlc docs -name AGENTS.md -o -name CLAUDE.md` under tracked paths prints nothing (closed `.NNNN-*` folders excepted if the spec says so).
- The root `AGENTS.md` routes block lists each typed entry file, and the T-0996 routing check passes.
- After one `tickets.py --root .sdlc roadmap` and one `close` run under the installed plugin, no old router file is written back.
- `bash plugins/sdlc/scripts/check.sh` (full) passes.

## Constraints
- Scope: `.sdlc/`, `docs/` and the routes block of the root `AGENTS.md` (the Goal names it; added at land for the host-root scope gate).
- Plugin folders (`plugins/*/AGENTS.md` + `CLAUDE.md`) stay as they are.
- Closed handoffs are not rewritten.
