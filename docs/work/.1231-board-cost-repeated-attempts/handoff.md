---
id: T-1231
issue: 566
title: "bug: sdlc: board.py counts a repeated attempt id twice in cost"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1231-t1231
worktree: ../nonoun-work.worktrees/T-1231-t1231
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`board.py` and `report.py` give the same cost for the same task.

## Context
`board.py` `cost` adds `cost_usd` for every `runs.jsonl` row. `report.py` counts a repeated attempt id once (T-1194, #529). On a fixture with one repeated attempt the T-1194 build saw $13.75 against $10.25.

## Acceptance criteria
- [ ] A fixture with a repeated attempt id gives the same total in `board.cost`, `report.py` and `budget.py status`. `board.cost` is higher on the base.
- [ ] Rows without an attempt id are all counted, and superseded step folders still count.
- [ ] `python3 plugins/sdlc/scripts/check.py` and `git diff --check` pass, and CHANGELOG Unreleased names the change.

## Constraints
Local checks only, with fixtures in temporary folders. Never contact real GitHub.

## Outcome

2026-12-20 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 3e85548edd48
- Changed: see commits
- Commits: fd52388 T-1231: board.py counts a repeated attempt once (#566); c27c914 T-1231: record lane T-1231-t1231
- Check: 1 A fixture with a repeated attempt id gives the same total in `board.cost`, `report.py` and `budge...: pass
- Check: 2 Rows without an attempt id are all counted, and superseded step folders still count: pass
- Check: 3 `python3 plugins/sdlc/scripts/check.py` and `git diff --check` pass, and CHANGELOG Unreleased nam...: pass
