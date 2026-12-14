---
id: T-1007
issue: 123
title: "A (red) criterion that starts with ( gets its red checkpoint or a deviation"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-13
claimed_by: nonoun-author 2026-12-13
branch: lane/T-1007-t1007
worktree: ../nonoun-work.worktrees/T-1007-t1007
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
A `(red)` acceptance criterion whose command starts with `(` (a subshell such as `( r=$PWD; ... )`) gets its pre-edit red checkpoint recorded, or `redck.py deviations` reports it as missing; it is never skipped silently.

## Context
- `docs/work/NOTES.md` lines 374, 381 and 382 (T-0996 steps 2 to 4): six, six and four `(red)` criteria, one pre-edit control recorded in total, and `redck.py deviations` printed no `process deviation:` line for the rest.
- The builders traced it to `plugins/sdlc/scripts/steps.py` `line_spans` (about line 799, `is_command`) returning no span for a criterion that starts with `(`; that cause is unverified.

## Acceptance criteria
- A `steps.py selftest` or `redck.py selftest` case: a handoff whose `(red)` criterion is a backticked subshell command starting with `(` yields a span and a recorded red checkpoint, and a run that skips its control makes `redck.py deviations` print a `process deviation:` line naming it.
- A mutated copy with the old parse fails the new case (red).
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.

## Outcome

2026-12-13 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 1bf5e50901d0
- Changed: see commits
- Commits: 7f3f52f T-1007: a subshell (red) criterion gets its red checkpoint; 65151c7 T-1007: record lane T-1007-t1007
- Check: 1 A selftest case: a backticked subshell `(red)` criterion yields a span and a recorded red checkpo...: pass
- Check: 2 A mutated copy with the old parse fails the new case (red): pass
- Check: 3 `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0: pass
- Follow-up: note: redck.py deviations on the artifacts dir printed no process... -> notes.md
