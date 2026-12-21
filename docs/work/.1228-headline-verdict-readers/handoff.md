---
id: T-1228
issue: 563
title: "bug: sdlc: lane finish and other readers still trust a verifier headline its criteria contradict"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1228-t1228
worktree: ../nonoun-work.worktrees/T-1228-t1228
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Every pipeline decision that asks whether a verifier passed uses `results.checked_verdict`, the rule T-1187 added.

## Context
T-1187 (#522) made step, solo, batch, fanout, board and close decisions read a contradicted or unparsed pass as `invalid`. Its verifier found readers outside that plan. On `main` at 1.0.73 these still call `results.key_value(..., "verifier")`: `lanes.py` 1625, 1745, 1750 and 2671; `dispatch.py` 1968; `plan_done.py` 110; `steps.py` 3133. `board.py` also shows the headline in its ticket column. Readers that look for `fail` (dispatch.py 2230 and 2616, steps.py 3177) may be right as they are: decide each one.

## Acceptance criteria
- [ ] For each reader that acts on a pass, a result with `## Verdict` pass and one criterion `fail` is refused or shown as invalid. The same fixture is accepted on the base.
- [ ] `lanes.py finish` on a lane whose newest verifier result is such a pass stops before it commits, with main unmoved and the lane open. A valid pass still lands.
- [ ] The report lists every remaining `key_value(..., "verifier")` call with the reason it stays.
- [ ] `python3 plugins/sdlc/scripts/check.py` and `git diff --check` pass, and CHANGELOG Unreleased names the change.

## Constraints
Local checks only, with fixtures in temporary folders. Never contact real GitHub.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: f3ae7893b00c
- Changed: see commits
- Commits: 1b57065 T-1228: finish, settle, board and advance act on the checked verdict (#563); d6fd27e T-1228: record lane T-1228-t1228
- Check: 1 each reader that acts on a pass refuses or shows invalid a Verdict-pass-plus-failed-criterion res...: pass
- Check: 2 `lanes.py finish` on a contradicted newest verifier pass stops before commit, main unmoved, lane ...: pass
- Check: 3 the report lists every remaining `key_value(..., "verifier")` call with its reason: pass
- Check: 4 `check.py` and `git diff --check` pass, CHANGELOG Unreleased names the change: pass
- Follow-up: note: the lane build is committed 1b57065fb although the builder report... -> notes.md
- Follow-up: note: steps.py 3284 verdict_or_none still returns the headline... -> notes.md
