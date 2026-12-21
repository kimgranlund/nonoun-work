---
id: T-1188
issue: 523
title: "sdlc: S2 Validate plan completion, loop subjects and per-plan stop records"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1188-t1188
worktree: ../nonoun-work.worktrees/T-1188-t1188
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Keep unmeasured work open, direct lane polling to the driver and isolate each plan’s stop and replan budget.

## Context
Sources: #501, #502, #503, #504

The SDLC plan checks accept incomplete timing and substring matches. The loop rule treats a status word as proof of running work. The driver stores one stop for an entire folder. Each can change when work continues or ends.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #501 Run #501 Steps to reproduce from `plugins/sdlc`. Also call `plan_check.check_plan` on each edited plan.
- #502 Run #502 Steps to reproduce from `plugins/sdlc`. Repeat with `check_plan(GOOD_PLAN)` replacing its K-002 `Measure:` line and changing `target: <= 15` to `target: 0` for the zero case.
- #503 Pipe each of the four #503 Steps to reproduce prompts separately into `python3 plugins/sdlc/scripts/plan_check.py loop`.
- #504 Run #504 Steps to reproduce from `plugins/sdlc`. Compare `state_path(a)` and `state_path(b)` and repeat with B in a separate directory.

## Expected
- #501 Reject malformed schedules before executing commands. Only a complete deferral can skip the current reading.
- #502 Require a complete ID, matching command or explicit measurement of the target in Done when.
- #503 Allow external review checks. Reject fixed polling of active lanes or roles with driver wake guidance.
- #504 Sibling files keep independent stops and counters. Preserve stopped plans from either older storage location.

## Actual
- #501 Preflight accepted every row. K-002 at 99 against <= 15 returned 1 for `now`, 0 for `Now` and `nwo`, and 0 with `(?, ?)` for `later`. The complete deferral retained `(reviewer, release)`.
- #502 Both modes flagged the missing measurement at the original target. Both passed an unrelated exit 0 at target 0, an ID with an extra digit and the measured command extended by `--extra`.
- #503 `Check the store review status` failed and `Check the store review state` passed. `Check active lanes` passed and `Check active lane status` failed. Removing `1h` cleared both failures.
- #504 Both siblings used `runtime/tasks/demo/plan-state.json`. B returned A’s stop reason on resume and cleared A. First replans returned 0 then 2. A separate folder had empty initial state and returned 0.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #501 Run `python3 plugins/sdlc/scripts/plan_done.py selftest`. Assert `Now`, `nwo`, empty timing and bare `later` produce `measure-row` naming K-002 in preflight and exit 2 in assessment. `now` must exit 1 at 99 and `later: reviewer, release` must exit 0 with both fields.
- [ ] #502 Run `python3 plugins/sdlc/scripts/plan_check.py selftest`. Both modes must report `done-measured` for missing results, incidental exit 0, longer IDs and extended commands. Exact IDs, exact commands and `Measured result reads 0` at target 0 must pass.
- [ ] #503 Run `python3 plugins/sdlc/scripts/plan_check.py selftest`. Both store review variants pass. Both active lane variants at `1h` produce `status-polls-running-work` with completion notification guidance. Omitting the interval clears that finding.
- [ ] #504 Run `python3 plugins/sdlc/scripts/plan_done.py selftest`. Stopping A leaves B empty and resuming B leaves A stopped. Both first replans return 0 and each second returns 2. Legacy stops and counters survive migration and a resumed stop stays cleared.

## Implementation plan

### Step 1: Validate schedules and measured outcomes
level: L2

#### Do
Work in `plugins/sdlc/scripts/plan_check.py` and `plugins/sdlc/scripts/plan_done.py`. For #501 add `measure_timing` to `plugins/sdlc/scripts/plan_doc.py` for literal `now` or `later:` with nonempty owner and trigger. Use it in `plan_check.py` preflight and `plan_done.py` assessment and later output. For #502 share one Done when matcher between goal and plan, excluding the fenced goal line. Compare whole IDs and normalized code spans, and require target-only matches in explicit measurement clauses. Extend `plan_done.py` selftest via `build` with `printf 99` and `plan_check.py` selftests by mutating GOOD_GOAL and GOOD_PLAN as above.

#### Verification
Run `python3 plugins/sdlc/scripts/plan_check.py selftest && python3 plugins/sdlc/scripts/plan_done.py selftest`. Require both to pass, including malformed timing before any measure call, preserved valid deferral and explicit versus incidental zero.

### Step 2: Identify the work being polled
level: L1

#### Do
For #503 replace standalone status keywords in `plugins/sdlc/scripts/plan_check.py` with checks for running roles, lanes and driver actions in fixed prompts. Add the four source prompts to `_selftest`, retaining the existing landed-lanes and dynamic controls.

#### Verification
Run `python3 plugins/sdlc/scripts/plan_check.py selftest`. Check both external variants pass and only fixed lane polling triggers the driver advice in this matrix.

### Step 3: Scope durable stop state to the plan file
level: L2

#### Do
For #504 key state and temporary writes by stable plan path under `order.records_dir` in `plugins/sdlc/scripts/plan_done.py`. Read keyed state first. Migrate legacy records-dir or adjacent `plan-state.json` on write only with an unambiguous owner. Refuse ambiguous legacy ownership with a diagnostic and leave the original intact. Document lookup in `skills/run-plan/references/run-rules.md` under the plugin. Extend `selftest` with sibling copies of `build` and seeded legacy stops at both locations.

#### Verification
Run `python3 plugins/sdlc/scripts/plan_done.py selftest`. Verify separate caps and stops, preserved `replans` after resume, no resurrected legacy stop and no mutation on ambiguous ownership.

## Constraints
Keep command safety checks, records-only behavior, existing driver exit codes and notes handling. Use temporary plans, local printf commands and text fixtures only. Do not alter shared task routing or start any work.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: cbe503fb8369
- Changed: see commits
- Commits: 58f4b8c T-1188: validate plan completion, loop subjects and per-plan stop records; f14cd88 T-1188: record lane T-1188-t1188
- Check: 1 (#501) plan_done selftest, malformed timing and valid deferral: pass
- Check: 2 (#502) plan_check selftest, done-measured in both modes: pass
- Check: 3 (#503) plan_check selftest, loop subjects: pass
- Check: 4 (#504) plan_done selftest, per-plan state: pass
- Follow-up: fix-now: docs/references/sdlc-internals.md:157 still says "plan-state.json... -> notes.md
- Follow-up: decide: docs/planning/compaction-prompt.md:39 lists plan-state.json as a... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/plan_check.py:243 STATUS_LOOP_RE flags any... -> notes.md
