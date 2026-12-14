---
id: T-1008
issue: 124
title: "Typed repos: .sdlc INSTRUCTIONS and by-hand name the typed files"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-13
claimed_by: nonoun-author 2026-12-13
branch: lane/T-1008-t1008
worktree: ../nonoun-work.worktrees/T-1008-t1008
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
In a typed repo (folders use CONTEXT.md, INDEX.md, INSTRUCTIONS.md, CONTRIBUTING.md), the prose `tickets.py` renders into `.sdlc/INSTRUCTIONS.md` and `.sdlc/by-hand.md` names the typed files, not the old `AGENTS.md`/`CLAUDE.md` pair, and points at a section that exists.

## Context
- `docs/work/NOTES.md` line 376: `plugins/sdlc/scripts/tickets.py` about line 3016, the `Folder layout` text rendered into a typed `.sdlc/INSTRUCTIONS.md` still lists `AGENTS.md` and `CLAUDE.md` as the allowed top entries of `.sdlc` and omits `INSTRUCTIONS.md`.
- Line 377: `tickets.py` about line 2951, a typed `.sdlc/by-hand.md` points at `docs/CONTEXT.md` "## Adding a document", which exists in neither the typed `docs/CONTEXT.md` nor `docs/CONTRIBUTING.md`.
- Line 375: the typed `.sdlc/CONTEXT.md` `Watcher` line naming `supervisor/CONTEXT.md` stays; it is correct and needs no change.
- An untyped repo keeps its current text.

## Acceptance criteria
- A `tickets.py selftest` case on a fresh typed init: `.sdlc/INSTRUCTIONS.md` `Folder layout` lists `CONTEXT.md` and `INSTRUCTIONS.md` and not `AGENTS.md` or `CLAUDE.md`; every section `.sdlc/by-hand.md` names exists in the file it names. An untyped init renders the old text unchanged.
- A mutated copy with the old typed text fails the new case (red).
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.

## Outcome

2026-12-13 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 39b3d5a30b2f
- Changed: see commits
- Commits: 53170db T-1008: typed repos get typed .sdlc INSTRUCTIONS and by-hand prose; adddefe T-1008: record lane T-1008-t1008
- Check: 1 tickets.py selftest typed case (Folder layout lists CONTEXT.md and INSTRUCTIONS.md, not AGENTS.md...: pass
- Check: 2 mutated copy with the old typed text fails the new case (red): pass
- Check: 3 `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0: pass
