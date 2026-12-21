---
id: T-1213
issue: 548
title: "context: C3 Check resolver routes and require evidence for each promotion"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1213-t1213
worktree: ../nonoun-work.worktrees/T-1213-t1213
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Require each resolver to accept its assigned classes and each promotion to have evidence for the specific class or question and role.

## Context
Sources: #471, #472, #473

Both validators accept references without checking what they authorize. The pipeline keeps only gate status and checks route targets by ID. The question validator checks the model pin but skips role qualifications and vacuously accepts empty decisions.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #471 In `plugins/context/skills/classify-and-resolve`, follow #471 Steps to reproduce with the irreversible automatic billing resolver. Also remove `slice` from the passed gate.
- #472 In `plugins/context/skills/classify-and-resolve`, run #472 Steps to reproduce, resetting the sample between mutations. For a shared target, route billing to on-call and add billing to its accepts list.
- #473 In `plugins/context/skills/decision-questions`, run #473 Steps to reproduce. Repeat as voter with empty `decisions` and `gate_ids`, then as suggester with gate basis omitted.

## Expected
- #471 Only the passed billing slice supports this resolver.
- #472 Check declared classes and fallback acceptance even when a resolver exists.
- #473 Separate reference matching from qualification for each decision input. Report incomplete evidence as unverified and block promotion.

## Actual
- #471 Strict validation exited 0 at stage 3 for `outage`, `all`, `billing` and omitted scope. Open `billing` exited 1 with `gate-not-passed`.
- #472 The three incompatible variants, baseline and valid shared target exited 0 without warnings. A missing target exited 1 with `unknown-resolver`.
- #473 Convention-only voter and suggester, empty voter, and omitted basis all exited 0 with no warnings. Stale exited 1 with `ungated-role`.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #471 `python3 -B plugins/context/skills/classify-and-resolve/tests/test_classify_and_resolve.py ValidatePipelineTests.test_promotion_scope` must assert exit 1 for foreign, aggregate, missing and open evidence, exit 0 for passed billing and rejection when that one gate also backs an outage route.
- [ ] #472 `python3 -B plugins/context/skills/classify-and-resolve/tests/test_classify_and_resolve.py ValidatePipelineTests.test_route_acceptance` must assert exit 1 naming billing/on-call, unclassified/billing-desk and unknown/billing-desk respectively. Retain the missing-target error and exit 0 for baseline and valid shared routing.
- [ ] #473 `python3 -B plugins/context/skills/decision-questions/tests/test_decision_questions.py ValidateQuestionsTests.test_role_evidence` must assert exit 1 for both convention-only promotions, absent proof, stale status, wrong model and empty promoted decisions. Require exit 0 for a checker, an owner-backed preselection at act 0.85 and a vote backed by a favorable hard-case comparison.

## Implementation plan

### Step 1: Check assignments and gate slices together
level: L2

#### Do
In `plugins/context/skills/classify-and-resolve/scripts/validate_pipeline.py`, validate `accepts` against active or inline classes plus `unclassified`. Group actual routes including fallback by target and check membership (#472). Retain gate records and compare each gated assignment with the passed slice (#471). Document in `references/{model,resolvers}.md` that a single gate covers one class. For gated shared handlers use one resolver ID and passed slice per class. Keep ungated many-to-one routes. Add the named tests in `tests/test_classify_and_resolve.py` using temporary YAML copies, scope existing positive gates to b and align broken fixture diagnostics.

#### Verification
`python3 -B plugins/context/skills/classify-and-resolve/tests/test_classify_and_resolve.py ValidatePipelineTests` must pass, including explicit failures for class mismatches and incomplete coverage, the successful matching gate and existing autonomy controls.

### Step 2: Require role-specific evidence per question
level: L2

#### Do
In `plugins/context/skills/decision-questions/scripts/validate_questions.py`, reject empty promoted inputs. For each input or rival, require a matching passed pinned gate with owner-only basis (#473). Document a structured `role_evidence` entry on the question set keyed by gate ID in `references/{model,growth}.md` and allow it in `SET_FIELDS`. Require a holdout evidence reference tied to the preselection band or margin for suggestions, and a comparison showing improvement or complementarity against existing judges on owner-tier hard cases for votes. Distinguish incompatible from unverified evidence in `ungated-role` errors. Extend `tests/test_decision_questions.py` using `template()` and temporary gate files. Update the pinned positive control.

#### Verification
`python3 -B plugins/context/skills/decision-questions/tests/test_decision_questions.py ValidateQuestionsTests` must pass. Confirm a suggestion cannot qualify a vote and missing evidence still emits an error without strict mode so pipeline validation sees it.

## Constraints
Keep the existing evaluation gate schema, status authority and scalar promotion_gate. Validate recorded evidence locally without interpreting free-text actions as proof, recomputing metrics, dispatching a resolver or invoking a model.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 71c3bc082067
- Changed: see commits
- Commits: 8935b1f T-1213: check resolver routes and require evidence for each promotion; ab16775 T-1213: record lane T-1213-t1213
- Check: 1 #471 test_promotion_scope asserts exit 1 for foreign, aggregate, missing and open evidence, exit ...: pass
- Check: 2 #472 test_route_acceptance asserts exit 1 naming billing/on-call, unclassified/billing-desk and u...: pass
- Check: 3 #473 test_role_evidence asserts exit 1 for both convention-only promotions, absent proof, stale s...: pass
- Follow-up: note: redck.py deviations printed no process deviation: lines, so no... -> notes.md
- Follow-up: note: Step verifications ValidatePipelineTests 22 tests and... -> notes.md
- Follow-up: note: Behavior change the builder already flagged: existing suggester or... -> notes.md
