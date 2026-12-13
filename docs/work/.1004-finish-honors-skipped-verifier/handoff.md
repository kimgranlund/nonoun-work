---
id: T-1004
title: "lanes.py finish honors a step's ## Skipped verifier entry as tickets.py close does"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-12
claimed_by: nonoun-author 2026-12-13
branch: lane/T-1004-t1004
worktree: ../nonoun-work.worktrees/T-1004-t1004
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
`lanes.py finish` lets a chain step pass its verdict gate through a recorded `## Skipped` verifier entry, the same way `tickets.py close` does, so finish and close never disagree.

## Context
- Found by the T-1002 verifier (2026-12-12, note): `plugins/sdlc/scripts/lanes.py` (~line 1606) passes `[]` as the skip entries to `tickets.gated_verifiers`, so a skip that lets `close` pass a step does not let `finish` pass it.
- Maintainer decision 2026-12-12: file it.

## Acceptance criteria
- A `lanes.py selftest` case: a chain task whose step 2 has a `## Skipped` verifier entry and no verifier result finishes; a copy with `[]` goes red on it.
- Existing `lanes.py selftest` cases pass unchanged.
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.

## Outcome

2026-12-13 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 58b601142873
- Changed: see commits
- Commits: 3573c2b T-1004: lanes.py finish honors a step's Skipped verifier entry; 8870e26 T-1004: record lane T-1004-t1004
- Check: 1 A lanes.py selftest case: a chain task whose step 2 has a ## Skipped verifier entry and no verifi...: pass
- Check: 2 Existing lanes.py selftest cases pass unchanged: pass
- Check: 3 bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA exits 0: pass
- Follow-up: note: redck.py deviations printed no process deviation lines; no red... -> notes.md
