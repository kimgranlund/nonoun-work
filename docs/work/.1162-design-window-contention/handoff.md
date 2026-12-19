---
id: T-1162
issue: 362
title: "bug: design: stabilize browser runner tests under load"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1162-t1162
worktree: ../nonoun-work.worktrees/T-1162-t1162
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Make the design browser runner’s stub test reliable during parallel checks while preserving its ability to catch real deadline, retry and missing-result failures.

## Context
Follow-up to #339 and #340. The [recovery loop](https://github.com/kimgranlund/nonoun-work/blob/91576158489a04af6f6efc3daad200f3859b0477/scripts/test-design-browser.sh#L144-L169) gives pending work six calls. The [classification test](https://github.com/kimgranlund/nonoun-work/blob/91576158489a04af6f6efc3daad200f3859b0477/scripts/test-design-browser.sh#L233-L249) expects a second stub to start and be interrupted. The [runner](https://github.com/kimgranlund/nonoun-work/blob/91576158489a04af6f6efc3daad200f3859b0477/scripts/check-design-browser.sh#L484-L540) may defer a start near its deadline. Startup overhead under contention is a hypothesis. Measure before changing the harness.

## Repro
1. Prepare two clean local copies of v1.0.62 on the same machine with Bash, Node, Python 3 and the repository’s fast-check prerequisites.
2. Run `bash scripts/test-design-browser.sh` alone in the first copy.
3. Start `bash plugins/sdlc/scripts/check.sh --fast --jobs 4` in the second copy.
4. While that suite runs, repeat `bash scripts/test-design-browser.sh` in the first copy.
5. Save both exit codes and the complete output for each run. To exercise selection, append a comment to `scripts/test-design-browser.sh` in a disposable copy and run `bash scripts/check-design.sh --changed HEAD`.

## Expected
The test reliably distinguishes an oversized first check, a later interrupted check and deferred checks. A successful recovery runs every registered ID and skips work already completed.

## Actual
On macOS at `af7f4cfa`, the restored, comment-only design check took 172 seconds under concurrent load and exited 1. The fast suite passed 59/59. The same design check passed alone in 98 seconds. The scripts are unchanged in v1.0.62. The failure is intermittent.

```text
not ok - calls with --window finish the work in the window (last exit 0)
not ok - the summary then passes: 30 of 30
not ok - each id ran once across the calls, the interrupted one twice
not ok - a suite over the window: exit 3, the check after others stopped, the rest left
not ok - the summary names it interrupted (the call ran out), not over-limit
```

## Acceptance criteria
- The harness proves bounded recovery, correct deadline classification and missing-ID detection. Isolated and overlapping runs pass the checks below.

## Implementation plan

### Step 1: Diagnose window failures and bound pending retries
level: L2

#### Do
Preserve per-call evidence in `scripts/test-design-browser.sh` through failure reporting. Record elapsed time, status, host termination reason, started IDs, newly passed IDs and remaining IDs. Distinguish startup delay, a running stub stopped at deadline and a call that starts nothing. Keep the real five-second interruption. Clear artificial delays only after verifying termination. Bound retries using the initial pending inventory and require measurable progress. Fail with diagnostics on a stall, unexpected exit or host timeout. Account for recorded interruptions.

#### Step acceptance criteria
- Run `bash scripts/test-design-browser.sh`. Verify the short host returns 124 during observed stub progress, progress stops after termination, and the incomplete summary exits 1.
- Force exit 3 with unchanged pending IDs in a disposable fixture. Verify bounded failure with diagnostics. Restore the fixture and verify the final summary matches the full ID inventory from `--list`.

### Step 2: Separate deadline outcomes and verify under contention
level: L2

#### Do
Have the first stub in the interruption case finish immediately and observe the second starting before the deadline. Keep it running past the deadline and verify launch order. Retain the separate first-check over-limit case. Repeat the isolated and concurrent commands in Repro three times each. Report every attempt with the revision, elapsed times, overlap, exit codes and diagnostics.

#### Step acceptance criteria
- Verify exit 1 and `over-limit` for a first oversized check, exit 3 and `interrupted` for a second check stopped after the first passed, then exit 0 for pending recovery without replaying the first check.
- Remove a completed record in a disposable results copy. Confirm `--summary` exits 1, names the missing ID and prints its targeted retry command.
- All three isolated and three concurrent harness runs pass, as do the overlapping SDLC fast runs. Run `bash scripts/check-design.sh --changed HEAD` with the harness edit present and verify that it selects and passes `@repo`. Run `git diff --check`.

## Constraints
Preserve production deadlines, real process termination, host bounds and negative controls. Avoid global timeout increases, unconditional retries and skipped assertions. If the evidence points to a runner defect, document a minimal reproduction before expanding scope.

## Outcome

2026-12-19 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 64ac49a00ab9
- Changed: see commits
- Commits: 42b820d T-1162: design browser runner test stable under load; edd0523 T-1162: record lane T-1162-t1162
- Check: 1 Task AC: the harness proves bounded recovery, correct deadline classification and missing-ID dete...: pass
- Check: 2 Plan gate, Step 1 AC1 (short host 124 during stub progress, progress stops, incomplete summary ex...: pass
- Check: 3 Plan gate, Step 1 AC2 (forced exit 3 with unchanged pending is a bounded failure with diagnostics...: pass
- Check: 4 Plan gate, Step 2 AC1 (first oversized check exit 1 over-limit; second stopped after the first pa...: pass
- Check: 5 Plan gate, Step 2 AC2 (completed record removed: `--summary` exits 1, names the missing ID, print...: pass
- Check: 7 Plan gate, Constraints (preserve deadlines, real termination, negative controls; no global timeou...: pass
- Check: 8 Plan gate, lint (ShellCheck 0.11.0 and 0.12.0): pass
- Follow-up: note: scripts/test-design-browser.sh: recovery stubs now run at 0 s, so a... -> notes.md
- Follow-up: note: the ticket's 172 s load failure was not reproduced on the old... -> notes.md
- Follow-up: note: posting the results on issue #362 is the factory's step after... -> notes.md
