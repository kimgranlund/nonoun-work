---
id: T-1214
issue: 549
title: "context: C4 Require answers in each represented direction and calibration for coverage"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1214-t1214
worktree: ../nonoun-work.worktrees/T-1214-t1214
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Prevent a strict evaluation from passing when a represented truth value has no answers or a coverage gate lacks development calibration.

## Context
Sources: #469, #470

`gate_status` skips zero-answer directions. `evaluate` finalizes gates before calculating calibration, so the runner can pass a run that `validate_suite.py` rejects.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #469 In `plugins/context/skills/evaluation-system`, follow #469 Steps to reproduce using the local echo target. Keep only the first proposition gate with `min_n: 4` and `min_coverage: 0.5`. Compare the original cases with p4, p5, p7 and p8 abstaining.
- #470 In `plugins/context/skills/evaluation-system`, follow #470 Steps to reproduce on the same first gate. Echo all eight expected answers without abstention, first without confidence, then with 1.0. Validate each output with `python3 scripts/validate_suite.py s.yaml --gates g.yaml --runs out/run.json`.

## Expected
- #469 Fail when a represented direction has zero answers and identify it. Skip a direction with no selected cases.
- #470 Require development calibration whenever the gate specifies minimum coverage. Keep holdout answers out of calibration.

## Actual
- #469 The baseline exited 1 with false accuracy 0.33. Abstaining on all false cases exited 0 and passed 4/4 at 0.5 coverage with false n=0 and null accuracy. The mirrored case also passed after correcting the false answers.
- #470 Without confidence the runner exited 0 and passed 8/8. The validator exited 1 with `uncalibrated-gate`. Both exited 0 with confidence or when `min_coverage` was removed. A holdout-only run with confidence also passed without calibration and failed validation.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #469 `python3 -B plugins/context/skills/evaluation-system/tests/test_evaluation_system.py RunSuiteTests.test_unanswered_direction` must assert strict exit 1 and a failed gate naming the unanswered direction in both outputs for each polarity. Expect exit 0 for eight correct answers and for a calibrated suite containing only the four true cases.
- [ ] #470 `python3 -B plugins/context/skills/evaluation-system/tests/test_evaluation_system.py RunSuiteTests.test_coverage_calibration` must assert strict runner and validator exits of 1 for missing calibration and holdout-only confidence, with a failed gate naming calibration. Require both exits 0 with development confidence or no coverage requirement.

## Implementation plan

### Step 1: Reject missing directional evidence
level: L1

#### Do
In `plugins/context/skills/evaluation-system/scripts/run_suite.py`, retain the filtered directions produced by `by_direction`. In `gate_status`, detect present entries with zero answers before comparing scores, keeping version and minimum sample checks first (#469). Add the named method to `tests/test_evaluation_system.py`. Use temporary copies of both proposition fixtures, the existing ECHO helper and separate output directories. For the mirror set every answer to gold with confidence 1.0 and abstain only on p1, p2, p3 and p6.

#### Verification
`python3 -B plugins/context/skills/evaluation-system/tests/test_evaluation_system.py RunSuiteTests.test_unanswered_direction RunSuiteTests.test_confidence_target_reports_coverage_calibration_directions_and_stale` must pass, retaining the baseline weak-direction note and stale status.

### Step 2: Check calibration before passing a coverage gate
level: L2

#### Do
In the same runner, compute `calibration` once from answered development cases before evaluating gates. Pass its availability to `gate_status`. If `min_coverage` is present and evidence is missing, return failed with an explicit calibration note before any pass (#470). Store the same calibration in the run. Document both decisions in `references/model.md`. Extend the same test file using the temporary fixtures and validate each generated run. For the holdout control set every case split to holdout and run with `--split holdout`.

#### Verification
`python3 -B plugins/context/skills/evaluation-system/tests/test_evaluation_system.py RunSuiteTests.test_coverage_calibration RunSuiteTests.test_stale_gate_fails_the_run_only_under_strict` must pass. Assert agreement across `run.json`, `report.md`, strict exit and validation for the four calibration cases, and retain stale precedence.

## Constraints
Use only the local echo adapter. Keep gate filtering, reported counts, null scores, version checks and the separation of development and holdout data intact. Keep holdout logs in temporary directories.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: cc2b445b6bb9
- Changed: see commits
- Commits: 61f5189 T-1214: evaluation-system requires answers in each direction and calibration for coverage; 8d8d4fc T-1214: record lane T-1214-t1214
- Check: 1 (#469) test_unanswered_direction: pass
- Check: 2 (#470) test_coverage_calibration: pass
- Check: 3 Step 1 verification (unanswered direction plus the existing confidence/coverage test): pass
- Check: 4 Step 2 verification (coverage calibration plus the stale-gate test): pass
- Check: 5 Neighbors: pass
- Follow-up: note: evaluation-system/references/model.md min_coverage row states that... -> notes.md
