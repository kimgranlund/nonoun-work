---
id: T-1195
issue: 530
title: "sdlc: S9 Honor the empty-gate override in fanout cover and settle"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1195-t1195
worktree: ../nonoun-work.worktrees/T-1195-t1195
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Apply one rule to recognized empty gates during landing, cover and forward settlement. Record the first real failure in the ledger.

## Context
Sources: #520

`merge_gate_close` handles accepted empty results separately. `cover_at`, also called by `settle_forward`, falls through to its generic nonzero check with pytest’s 5 still set.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #520 Run #520 Steps to reproduce from `plugins/sdlc`. Repeat with `Ran 0 tests` and exit 0. To exercise `settle_forward`, stub `ledger_rel` to return `('ledger', d)`, `git` to return `NS(returncode=1, stdout='base')`, and `merge_into_integration` to call its final callback with `(d, d)`. Set `a.root='.sdlc'` and `a.no_gate_lock=True`.

## Expected
- #520 Accept recognized empty results only with the override. Continue to the next gate or record success if done. Preserve actual failures.

## Actual
- #520 With the flag, `gate_vacuous` recognized pytest exit 5. Cover returned 5 and forward settlement returned 1. Both recorded 5 and skipped the second gate. Empty exit 0 ran the second gate and recorded its result.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #520 Run `PYTHONPATH=plugins/sdlc/scripts python3 -B -c 'import fanout as f; f.empty_gate_selftest()'`. Allowed empty 0 and 5 followed by success must record 0 and both logs. Without the flag, stop at the empty gate with nonzero ledger status. Under both settings, a genuine 1 or a 7 after a passing gate must retain that code and failing log.

## Implementation plan

### Step 1: Share the gate decision and test ledger outcomes
level: L1

#### Do
For #520 in `plugins/sdlc/scripts/fanout.py`, add `gate_decision` beside `gate_vacuous` returning the empty classification and effective code. Use it after landing’s timeout handling and in `cover_at` before testing failure. Map allowed empties to 0, refused empties to `rc or 1` and leave other codes unchanged. Add a raising `empty_gate_selftest()` called by `selftest` case 19. Adapt the source mocks for cover and settle, with temporary logs and one ledger per case. Check the shared landing decision, call order, ledger code and log path.

#### Verification
Run `PYTHONPATH=plugins/sdlc/scripts python3 -B -c 'import fanout as f; f.empty_gate_selftest()'`. Expect exit 0. Include a final allowed empty 5 with no following gate, a subsequent failing 7 after allowed empty 5 and an unrelated exit 5 without pytest or empty output markers. Only the first of these should pass.

## Constraints
Preserve existing empty detection, failure diagnostics, lock retries, ledger format and settle’s public 0 or 1 verdict. Stub all Git and gate execution. Do not start lanes or merge branches.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 25d1aa417079
- Changed: see commits
- Commits: 94ff606 T-1195: honor the empty-gate override in cover and forward settlement; 415fda9 T-1195: record lane T-1195-t1195
- Check: 1 #520 `empty_gate_selftest()` covers allowed empty 0 and 5, refused empties, and genuine 1 and 7: pass
- Follow-up: note: plugins/sdlc/scripts/fanout.py:2068 landing's use of gate_decision... -> notes.md
