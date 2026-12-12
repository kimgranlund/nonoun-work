---
id: T-0999
title: "Migrate this repository to typed ICM folder files with migrate-context, after the release that carries T-0996"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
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

## Outcome

2026-12-12 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 2857cac91089
- Changed: see commits
- Commits: 6956ec7 T-0999: name the root AGENTS.md in the scope line; 16f4e02 T-0999: migrate this repository to typed ICM folder files; b384f38 T-0999: record lane T-0999-t0999
- Check: 1 `onboard.py migrate-context` dry run prints the plan, `--apply` moves every pair, rerun is a no-op: pass
- Check: 2 no `AGENTS.md` or `CLAUDE.md` under `.sdlc/` or `docs/`: pass
- Check: 3 root `AGENTS.md` routes block lists each typed entry file, routing check passes: pass
- Check: 4 after one `roadmap` and one `close` under the installed plugin no old router file is written back: pass
- Check: 5 `bash plugins/sdlc/scripts/check.sh` (full) passes: pass
- Follow-up: note: docs/reports/supervisor-live-run is a report evidence folder that... -> notes.md
