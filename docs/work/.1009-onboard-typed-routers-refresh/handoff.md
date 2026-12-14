---
id: T-1009
issue: 125
title: "Onboard in typed repos: migrate v1 topics pairs, extend the refresh rule"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-13
claimed_by: nonoun-author 2026-12-13
branch: lane/T-1009-t1009
worktree: ../nonoun-work.worktrees/T-1009-t1009
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
Onboard handles typed repos end to end: `migrate-context` removes v1 topics pairs under `.sdlc/work` and `.sdlc/notes`, and the standing managed-block refresh rule covers the typed homes of managed text.

## Context
- `docs/work/NOTES.md` line 383: `plugins/sdlc/scripts/onboard.py` about line 2182, `SDLC_ROUTERS` and `SDLC_PAIRS` do not list `.sdlc/work` or `.sdlc/notes`, so a v1 `layout: topics` repo (pairs written by `tickets.py` about line 3208) keeps them after `migrate-context`.
- Line 373: `plugins/sdlc/skills/onboard/SKILL.md` about line 54, the refresh rule allows a diff that touches only managed blocks in `docs/**/CONTEXT.md`; in a typed repo the generated lists live in `docs/**/INDEX.md` and the routes block in the root `AGENTS.md`, which line 55 forbids.
- Maintainer decision 2026-12-14: the rule extends to managed blocks in `docs/**/INDEX.md` and the `sdlc:routes` block of the root `AGENTS.md`; any change outside those blocks still asks.

## Acceptance criteria
- An `onboard.py selftest` case: a v1 topics fixture holding `.sdlc/work` and `.sdlc/notes` AGENTS.md/CLAUDE.md pairs migrates with no pair left, and `onboard.py check`, `docs_check.py` and `tickets.py check` exit 0 on it; a mutated copy without the new entries fails (red).
- `plugins/sdlc/skills/onboard/SKILL.md` states the extended rule: managed blocks in `docs/**/CONTEXT.md`, `docs/**/INDEX.md` and the `sdlc:routes` block of the root `AGENTS.md`; nothing outside a managed block.
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.

## Outcome

2026-12-13 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 761320c46bc7
- Changed: see commits
- Commits: 1726195 T-1009: onboard migrates v1 topics pairs; refresh rule covers INDEX.md and the routes block; c31c2bd T-1009: record lane T-1009-t1009
- Check: 1 onboard.py selftest case for v1 topics pairs, with a red mutant: pass
- Check: 2 SKILL.md states the extended rule: pass
- Check: 3 `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0: pass
- Follow-up: note: the red-checkpoint deviation check redck.py deviations printed no... -> notes.md
