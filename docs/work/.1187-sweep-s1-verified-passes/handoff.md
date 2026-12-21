---
id: T-1187
issue: 522
title: "sdlc: S1 Require current, valid verification before advancing or reporting a pass"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1187-t1187
worktree: ../nonoun-work.worktrees/T-1187-t1187
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Only credit a pass that agrees with its criteria and applies to the latest build. Require valid review evidence before settling a deferred review.

## Context
Sources: #496, #497, #498, #499, #500

Several consumers read a headline without validating the report or comparing run order. The board also accepts prefixes. The existing result schema and recorded attempt order can serve all five consumers.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #496 From `plugins/sdlc`, run the temporary fixture in #496, Steps to reproduce. Repeat with the reports and `runs.jsonl` under `.sdlc/runtime/tasks/tk/step-1/`.
- #497 Run #497, Steps to reproduce, from `plugins/sdlc`. Compare validation, `steps.next_action` and `fanout.solo_verdict` on the three criterion lines.
- #498 Run #498, Steps to reproduce, from `plugins/sdlc` with mocked Git. Repeat without the review verdict and with `pass-with-notes` beside the blocking finding.
- #499 Follow #499, Steps to reproduce, in `plugins/sdlc`. Run `python3 scripts/board.py --root DIR` on the temporary step with each of the four verdicts.
- #500 Follow #500, Steps to reproduce, from `plugins/sdlc`. Run `bash scripts/bench-summary.sh --bench-dir DIR` and repeat with a passing headline above a failed criterion.

## Expected
- #496 The rebuild requires fresh verification before ordinary closure.
- #497 A passing headline cannot override a failed or malformed criterion at a decision boundary.
- #498 Role-identified review evidence must satisfy the review contract and have a passing verdict.
- #499 Unknown verdicts remain unresolved and count toward the existing retry limit.
- #500 Only current, valid passes count. Stale and invalid reports are distinguishable without altering the hidden grade or accounting.

## Actual
- #496 With builder → pass → builder, the original board showed 50% awaiting verification. In both layouts preflight returned ready and close exited 0 with `verdict: pass` in Outcome.
- #497 All three yielded done and pass. Validation flagged `fail. Evidence: exit 1` but silently skipped `fail: exit 1`.
- #498 All three invalid reviews changed the verifier and made `owner_settled_hold` true. A changes-required review was refused.
- #499 Both `pass pending review` and `pass/fail` displayed green at 100% while `steps.verdict_or_none` returned None. Exact pass and fail displayed correctly.
- #500 The stale row reported hidden fail, one pass, two attempts and $3. The contradictory report also counted as one pass.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #496 `python3 plugins/sdlc/scripts/codex-selftest.py VerifierEvidenceTests.test_close` passes for both layouts. Stale and fresh-fail cases refuse preflight and close without changing status, Outcome or notes. A new pass after the rebuild allows both.
- [ ] #497 `python3 plugins/sdlc/scripts/codex-selftest.py VerifierEvidenceTests.test_criteria` passes. Both bad lines fail validation and block advancement in step, solo, batch and fanout decisions. The all-pass control advances, a missing verdict retries and a fully owner-settled deferred fail still qualifies in branch verification.
- [ ] #498 `python3 plugins/sdlc/scripts/codex-selftest.py VerifierEvidenceTests.test_review` passes. Missing verdict, blocking pass, blocking pass-with-notes and changes-required each refuse with code 2 and unchanged verifier bytes. A valid pass and ordinary non-review evidence each settle once.
- [ ] #499 `python3 plugins/sdlc/scripts/codex-selftest.py VerifierEvidenceTests.test_board` passes. Each malformed value alone requests a rerun at 50%, two consecutive unknowns stop for review, exact pass shows 100% and fail remains red at 50%.
- [ ] #500 `python3 plugins/sdlc/scripts/codex-selftest.py VerifierEvidenceTests.test_bench` passes. First pass, rebuild without verification, fresh recheck and contradictory pass count 1, 0, 1, 0 respectively. Distinct stale and invalid diagnostics accompany the two zeros. Hidden stays fail, attempts stay 1, 2, 2, 1 and costs stay $2, $3, $4, $2.

## Implementation plan

### Step 1: Validate reports before advancing or settling a hold
level: L2

#### Do
In `plugins/sdlc/scripts/results.py`, make `_criteria_error` reject unparsed Criteria bullets and add a checked verdict reader using the existing schema. For #497 apply it to pass decisions in `steps.py` and `fanout.py`, including both branch sources. Keep an invalid current report distinct from absent evidence so lookup cannot fall back to an older pass. For #498 validate identified ui-designer reviews in `dispatch.py::settle_held` before appending and keep the passing-verdict requirement. Correct placeholder positive fixtures such as `1. ok` in results and Codex selftests and add Mode review to the positive dispatch fixture. Add `VerifierEvidenceTests(unittest.TestCase)` in `plugins/sdlc/scripts/codex-selftest.py` with temporary directories, mocked Git and the source fixtures as test_criteria and test_review.

#### Verification
`python3 plugins/sdlc/scripts/codex-selftest.py VerifierEvidenceTests.test_criteria VerifierEvidenceTests.test_review` exits 0. Invalid passes cannot advance or settle. Valid passes and properly settled holds still work.

### Step 2: Check recorded attempt order in closure and benchmarks
level: L2

#### Do
For #496 and #500 use `order.newest` for both roles and `order.counts_after` when a builder exists. Apply the checked verdict to current reports in `plugins/sdlc/scripts/tickets.py::gated_verifiers` and the Python read in `plugins/sdlc/scripts/bench-summary.sh`. Keep preflight and close on the same gate before writes. Exclude stale evidence from Outcome and distinguish stale from invalid benchmark reports on stderr. Add test_close and test_bench to VerifierEvidenceTests using temporary local ticket and benchmark roots with explicit run order.

#### Verification
`python3 plugins/sdlc/scripts/codex-selftest.py VerifierEvidenceTests.test_close VerifierEvidenceTests.test_bench` exits 0. A rebuild removes credit until a fresh pass and a current failure blocks closure. Run `python3 plugins/sdlc/scripts/codex-selftest.py -k test_bench_summary` to preserve canonical and legacy rows.

### Step 3: Use canonical verdicts for board status and retries
level: L1

#### Do
For #499 replace both prefix checks in `plugins/sdlc/scripts/board.py::step_row` with the canonical verdict reader used by steps, including the inherited state and the reverse retry scan. Check a reported pass against its criteria. Add test_board to VerifierEvidenceTests with the four source values and a two-result sequence, isolating `SDLC_BOARD_STATE_DIR` in the temporary directory.

#### Verification
`python3 plugins/sdlc/scripts/codex-selftest.py VerifierEvidenceTests.test_board` exits 0. Only a recognized valid pass completes the step, and consecutive unknowns escalate.

## Constraints
Keep schema ownership in results.py and ordering in order.py, including unrecorded and legacy headerless reads where supported. Preserve explicit waivers, inherited failures, batch scope, owner matching and benchmark table columns. Use local fixtures only, with no live dispatch, merge or remote ticket writes.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: acde3fab24a3
- Changed: see commits
- Commits: 5ce008e T-1187: keep the ticket skill under the packaging size limit; 75a66c0 T-1187: require a current, valid verification before a pass counts; c931f87 T-1187: record lane T-1187-t1187
- Check: 496 test_close passes for both layouts, stale and fresh-fail refuse, a new pass allows: pass
- Check: 497 test_criteria passes, both bad lines fail validation and block step, solo, batch, fanout and bran...: pass
- Check: 498 test_review passes, four refusals with rc 2 and unchanged bytes, valid pass and non-review eviden...: pass
- Check: 499 test_board passes, malformed values request rerun at 50%, two unknowns stop, exact pass 100%, fai...: pass
- Check: 500 test_bench passes, counts 1, 0, 1, 0 with distinct stale and invalid diagnostics, hidden, attempt...: pass
- Follow-up: note: plugins/sdlc/scripts/results.py:294 CRITERION_BULLET_RE accepts... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/lanes.py:1621, 1729, 1734 and 2655 still read... -> notes.md
- Follow-up: note: selftests of the changed scripts all pass: results, steps, board... -> notes.md
