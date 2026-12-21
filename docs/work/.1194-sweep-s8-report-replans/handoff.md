---
id: T-1194
issue: 529
title: "sdlc: S8 Include superseded runs in task report totals after replanning"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1194-t1194
worktree: ../nonoun-work.worktrees/T-1194-t1194
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Preserve all historical spend, tokens and active minutes when a step is replaced. Keep only current steps in progress and next actions.

## Context
Sources: #512

`report.collect` reuses the active step list for accounting. `board.cost` includes superseded steps and `budget.spend` already counts their runs. Both legacy and runtime records show the discrepancy.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #512 Run #512’s Steps to reproduce from `plugins/sdlc`. Also use `_records_fixture` with `runtime` false and true, a $10 `budget_usd`, and two successive archives containing the $4.25 run and an unpriced 30-second, 15-token run. Let the fake runner delegate `budget.py status` to the local script.

## Expected
- #512 Include each historical run once. Archive status must have no effect on the current step.

## Actual
- #512 The original report stayed at $1.50, 15 tokens, one minute and one priced run while the board reached $5.75. Both additional fixtures showed $3.25 and zero unpriced runs despite a 75% budget reading and $7.50 board total.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #512 Run `python3 plugins/sdlc/scripts/report.py selftest`. The original fixture must move from $1.50 to $5.75, 415 tokens, three minutes and two priced runs. Both layout fixtures must show $7.50, 75%, 415 tokens, 2.5 minutes, three priced runs and one unpriced run. Archived attempts must stay out of active work.

## Implementation plan

### Step 1: Separate cost discovery from active step selection
level: L1

#### Do
In `plugins/sdlc/scripts/report.py` (#512), enumerate task and step `runs.jsonl` files under `order.records_dir(task)` for cost only. Use `order.STEP` to include superseded directories. Read unique paths through `RULES["read_runs"]` and count nonempty attempt IDs once as in `budget.spend`, retaining every row without an ID. Leave `step_dirs` and `all_attempts` unchanged. Extend `selftest` with the original fixture and both `_records_fixture` variants above. Include a stale running attempt in an archive, a duplicate attempt ID and a malformed archived row as separate controls.

#### Verification
Run `python3 plugins/sdlc/scripts/report.py selftest`. Check the $5.75 and $7.50 totals against `board.cost` before duplicating a row. Repeating an attempt ID leaves totals unchanged, malformed history yields unknown cost and the live step stays selected.

## Constraints
Keep the report schema and existing unpriced and unreadable data behavior. Use temporary repositories and the local budget script. Leave board, budget and replan behavior unchanged.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 378a2fce9d7f
- Changed: see commits
- Commits: 1132952 T-1194: include superseded runs in task report totals; c04420f T-1194: record lane T-1194-t1194
- Check: 1 #512 `python3 plugins/sdlc/scripts/report.py selftest`, original and both layout fixtures, archiv...: pass
- Follow-up: note: plugins/sdlc/scripts/board.py:110 cost does not dedupe attempt ids... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/report.py _cost_runs_active is module-level... -> notes.md
