---
id: T-1002
title: "lanes.py finish lands a chain ticket whose verifier results are per step"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-11
claimed_by: nonoun-author 2026-12-12
branch: lane/T-1002-t1002
worktree: ../nonoun-work.worktrees/T-1002-t1002
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
`lanes.py finish` lands a full-chain ticket: when the task has `step-<n>/` dirs, the verdict gate requires every step's newest verifier result to pass (as `tickets.py close` already does) instead of a ticket-level verifier result.

## Context
- Observed 2026-12-12 on T-0996: all 4 step verifiers passed, but `lanes.py finish T-0996-t0996` stopped with `verdict: stopped: no verifier result; nothing merged`. The verdict gate reads `order.newest(<task records dir>, 'verifier')` only (lanes.py ~line 1600). The factory landed it by hand: close in the lane, merge main into the lane, merge into main, `lanes.py close`.
- `steps.py next` on step 4 also printed `rebuild L4` after the step verifier passed, because the builder's result was `blocked` with a criterion amend the factory applied; finish should rely on the newest verifier result per step.

## Acceptance criteria
- A lanes.py selftest case: a chain task with two steps, each with a passing verifier result and no ticket-level one, finishes (closes, merges, closes the lane); a case where one step's newest verifier failed stops at `verdict`. A copy with today's gate goes red on the first case.
- A solo ticket finishes exactly as before (existing selftests unchanged).
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.

## Outcome

2026-12-12 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 7a0fc9d4b11f
- Changed: see commits
- Commits: f413190 T-1002: lanes.py finish lands chain tickets; 0dbf036 T-1002: record lane T-1002-t1002
- Check: 1 Selftest case: chain task, two steps each with a passing verifier result and no ticket-level one,...: pass
- Check: 2 A solo ticket finishes exactly as before (existing selftests unchanged): pass
- Check: 3 `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0: pass
- Follow-up: note: plugins/sdlc/scripts/lanes.py:1606 passes as the skip entries to... -> notes.md
