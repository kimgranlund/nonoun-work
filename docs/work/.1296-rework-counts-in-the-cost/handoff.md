---
id: T-1296
issue: 669
title: "sdlc: a builder sent back after a failed check adds its cost to the ticket"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-22
claimed_by: nonoun-author 2026-12-22
branch: lane/T-1296-t1296
worktree: ../nonoun-work.wt/T-1296-t1296
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
The recorded cost of a ticket includes the work a solo does after a failed check.

## Context
A solo that is resumed after a failed check keeps its agent id and its transcript, so its cost grows. `dispatch.py record` on the same dispatch file then prints `solo recorded` without a cost: `solo_run.complete` prices only a row whose `usage` is null, so the first figure stays. In release 1.0.86 four tickets were recorded too low, $87.34 instead of $104.01, one of them $15.38 instead of $24.05. A verifier that is resumed has the same gap where its record is not renewed.

## Acceptance criteria
- [ ] 1. Recording the same solo dispatch again, for the same agent, after its transcript grew, updates `usage`, `cost_usd` and the duration of its one row and prints the new cost. No second row is added.
- [ ] 2. Recording it again with an unchanged transcript changes nothing, and a lower or missing figure never replaces a higher one.
- [ ] 3. A record for another agent id does not reprice the row.
- [ ] 4. The same holds for a verifier row that is recorded again for the same agent, or the report shows that it already does.
- [ ] 5. The selftests of `solo_run.py` and `dispatch.py` that cover recording pass, and each new case fails without the change.

## Constraints
- Touch only the files below, plus one changelog fragment.
- No GitHub writes, no CI, no paid calls, no installs.
- Files: `plugins/sdlc/scripts/solo_run.py`, `plugins/sdlc/scripts/dispatch.py`
- Shared: `changelog.d/**`, `plugins/design/changelog.d/**`

## Outcome

2026-12-23 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: e4b34778bae4
- Changed: see commits
- Commits: 488e36a T-1296: sdlc: a builder sent back after a failed check adds its cost to the ticket
- Check: 1 Same solo dispatch, same agent, grown transcript updates the one row and prints the new cost: pass
- Check: 2 Unchanged changes nothing, a lower or missing figure never replaces a higher one: pass
- Check: 3 Another agent id does not reprice the row: pass
- Check: 4 The same holds for a verifier row: pass
- Check: 5 Recording selftests pass and each new case fails without the change: pass
- Follow-up: decide: plugins/sdlc/scripts/dispatch.py:2113 a completed verifier that was... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/solo_run.py:439 record --no-result by another... -> notes.md
- Follow-up: note: the builder's report says all new solo_run.py cases failed before... -> notes.md
- Follow-up: note: docs/work/1296-rework-counts-in-the-cost/skips.md is untracked in... -> notes.md
- Follow-up: note: hooks/block-stray-worktree.sh refused the throwaway prefix the... -> notes.md
