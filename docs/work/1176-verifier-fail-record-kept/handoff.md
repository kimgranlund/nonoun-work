---
id: T-1176
issue: 376
title: "sdlc: a verifier resumed after a fail keeps no record of the fail"
type: bug             # feature | bug | chore | spike | idea
status: proposed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A verifier that returns fail and is then resumed to a pass leaves a record of the fail, so `digest.py`'s "verifier fail then pass" learning source sees it.

## Repro
1. `cat .sdlc/runtime/tasks/1161-quoted-pickup-sha/runs.jsonl` in the main checkout: one verifier row (`verifier-L1.md`).
2. `sed -n 2,3p .sdlc/runtime/tasks/1161-quoted-pickup-sha/verifier-L1.md`: the verdict reads `pass`.
3. `python3 plugins/sdlc/scripts/digest.py collect --since 2026-12-19` proposes no T-1161 learning.

## Expected
The first verdict (fail: the results comment was not yet posted, learning 2 of the hand-made 2026-12-19 page) is kept as its own result file and `runs.jsonl` row, or the resumed pass names the fail it replaced.

## Actual
Observed: `runs.jsonl` holds one verifier row and `verifier-L1.md` reads pass; the fail appears only in the factory log. That the resumed verifier rewrote the file in place is a guess (see Context).

## Context
Found by T-1173's comparison (`docs/reports/2026-12-19-ship-digest-comparison.md`, learnings row). Guess: a SendMessage resume of a finished verifier reuses its result path, and `dispatch.py record` records once per dispatch, not per verdict.

## Constraints
The failing test lands before or with the fix, never after.
