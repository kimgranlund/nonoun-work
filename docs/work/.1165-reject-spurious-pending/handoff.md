---
id: T-1165
issue: 365
title: "bug: design: reject exit 3 when no browser checks remain"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1165-t1165
worktree: ../nonoun-work.worktrees/T-1165-t1165
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Reject a recovery call that reports more work after all pending checks have passed.

## Context
P3 follow-up to #362. The [runner](https://github.com/kimgranlund/nonoun-work/blob/f34b2581c643cbf93450d379a90cdacac84d9d31/scripts/check-design-browser.sh#L560-L568) returns 3 when checks remain and 0 when they are complete. The [test helper](https://github.com/kimgranlund/nonoun-work/blob/f34b2581c643cbf93450d379a90cdacac84d9d31/scripts/test-design-browser.sh#L132-L155) rejects an early 0 but accepts a final 3 if the call made progress. Once the pending file is empty, the loop ends and the final log statement returns success. This can mask a future runner regression. The production runner behaved correctly in all six acceptance trials.

## Repro
1. Use a clean checkout of v1.0.63 or `f34b2581c` with Bash.
2. Run this self-contained probe at the repository root. It calls the real recovery helper with a controlled summary and host.

```bash
bash <<'PROBE'
#!/usr/bin/env bash
# Run from the root of a trusted v1.0.63 checkout.
set -u
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
sed -n '/^recover() {$/,/^}$/p' scripts/test-design-browser.sh > "$T/recover.sh"
source "$T/recover.sh"
gate() { return 1; }
host() {
  calls=$((calls+1))
  local result=0 ids=''
  case $mode in
    done) ids="a b" ;;
    early) ids="a" ;;
    stall) result=3 ;;
    resume) if [ "$calls" = 1 ]; then ids=a; result=3; else ids=b; fi ;;
    replay) ids=a; result=3 ;;
    timeout) result=124 ;;
    spurious) ids="a b"; result=3 ;;
  esac
  { for id in $ids; do echo "ok   stub (0s) [$id]"; done
    echo "evidence: exit $result"
  } > "$2"
  return "$result"
}
printf 'a\nb\n' > "$T/ids"
errors=0
for mode in done early stall resume replay timeout spurious; do
  calls=0
  recover demo "$mode"; status=$?
  case "$mode" in
    done|resume) want=0 ;;
    *) want=1 ;;
  esac
  echo "$mode: expected $want, received $status in $calls call(s) with $(wc -l < "$T/$mode.pending" | tr -d ' ') pending"
  if [ "$status" != "$want" ]; then errors=$((errors+1)); fi
done
exit "$errors"
PROBE
```

## Expected
Only `done` and `resume` succeed. The helper rejects `spurious` in one call with no IDs left. The probe exits 0 when all seven cases match.

## Actual
The probe exited 1 on v1.0.63 and `f34b2581c`. Six cases matched. The remaining line was

```text
spurious: expected 1, received 0 in 1 call(s) with 0 pending
```

## Acceptance criteria
- [ ] The seven-case probe passes and the new fixture detects a missing guard.
- [ ] The harness and changed-file checks pass with the production runner, deadline arithmetic, host timeouts and retry budget unchanged.

## Implementation plan

### Step 1: Reject exit 3 when recovery has no pending checks
level: L1

#### Do
1. Add a regression case beside the stall control in `scripts/test-design-browser.sh`. Give it its own tag and a temporary `GATE` inside a subshell so the real gate is restored. Use the existing `host` wrapper. Have the fake gate emit one successful result for every pending ID and exit 3. Assert that `recover` returns 1 immediately, logs the call number and reason, and makes no further call.
2. After subtracting newly passed IDs in `recover()`, require at least one remaining ID for exit 3, including on the last permitted call. Keep the existing progress check and the corresponding rejection of exit 0 with pending IDs. Write the new failure to the fixture’s calls log.
3. Preserve the actual interrupted-run scenario and its checks for termination, missing results and replayed IDs. Keep the change local to the harness.

#### Verification
- Run the reproduction above. The spurious final status must fail before the fix and the probe must pass after it. Confirm that a genuine partial exit 3 followed by exit 0 succeeds.
- Run `bash scripts/test-design-browser.sh` with the regression case before and after the guard. The case must detect the old behavior. The restored suite must exit 0 with the stall, deadline, inventory and retry controls intact.
- Run `bash scripts/check-design.sh --changed HEAD` while the harness edit is uncommitted. Confirm it selects and passes `@repo`. Run `shellcheck -S warning scripts/test-design-browser.sh` and `git diff --check`. Record the tested revision and before/after results on this issue.

## Tested guard

In a disposable copy, inserting the following check in the `0 | 3)` branch between the progress check and the existing exit-0 check passed all seven focused cases.

```bash
if [ "$rc" = 3 ] && [ ! -s "$pend" ]; then
  echo "recover: call $i exited 3 with no ids pending" >>"$ev"
  return 1
fi
```

## Constraints
Keep the fix in `scripts/test-design-browser.sh`. No production behavior changes, timeout increases or blanket retries.

## Outcome

2026-12-19 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: b9f3ff096cc3
- Changed: see commits
- Commits: 79a242b T-1165: recovery rejects exit 3 with nothing pending; fef58ad T-1165: record lane T-1165-t1165
- Check: 1 The seven-case probe passes and the new fixture detects a missing guard: pass
- Check: 2 The harness and changed-file checks pass with the production runner, deadline arithmetic, host ti...: pass
- Check: 3 Plan gate: reproduction fails before and the probe passes after, genuine partial exit 3 then exit...: pass
- Check: 4 Plan gate: suite detects the old behavior and the restored suite exits 0 with stall, deadline, in...: pass
- Check: 5 Plan gate: check-design selects and passes @repo, shellcheck and git diff --check clean, tested r...: pass
