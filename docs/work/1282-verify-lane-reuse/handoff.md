---
id: T-1282
issue: 651
title: "bug: sdlc: Reject partial lane matches and invalid targets"
type: bug             # feature | bug | chore | spike | idea
status: claimed        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1279]    # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-22
claimed_by: nonoun-author 2026-12-22
branch: lane/T-1282-t1282
worktree: ../nonoun-work.wt/T-1282-t1282
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
budget_usd: 30
---

## Goal

Make probe and open agree on the exact task they can reuse and reject invalid integration targets before changing repository state.

## Context

Follow-up to #595 (T-1254). Depends on #648 (T-1279) because both edit the destination lookup in `plugins/sdlc/scripts/lanes.py`. Use its resolved path. Reproduced on v1.0.84, reviewed against ed3a48b. The standalone branch lookup in `locate` can return an existing registration without reconciling the requested task and path.

## Repro

Use a fresh disposable Git fixture with a committed main. Run the following arguments through `t.lanes(...)` or invoke `python3 "$scripts/lanes.py"` inside the fixture.

1. `open original --agent codex --branch codex/second`. Record the lane path, branch, owner and registration.
2. `probe second --agent codex` and `open second --agent codex`. Compare the proposed task and path with the registration for original.
3. In a fresh fixture try both `probe badtarget --agent codex --into bad..ref` and `open badtarget --agent codex --into bad..ref`. Compare registrations, refs, paths and lane records before and after.

## Expected

Refuse conflicting identity or an invalid target with actionable feedback and no mutation. Reuse an exact match for the same task and owner.

## Actual

The second task was directed to the original checkout based on branch alone. Probe accepted the invalid target and open registered a lane with it.

## Acceptance criteria

Run `python3 plugins/sdlc/scripts/lanes.py selftest --shard 3/4` against the onboarding and refusal cases.

- [ ] Probe and open both reject the original/second collision, the converse path-only collision and conflicting owner or target. The original checkout is unchanged. Reinstating a branch-only match fails the test.
- [ ] Both commands reject `bad..ref` before any directory, ref, claim or record is created. A valid documented target succeeds. Removing target validation fails the invalid-ref fixture.
- [ ] Exact repeat requests reuse a single lane. Verify Codex and Claude, documented ticket branch overrides, configured roots, registered legacy paths and host-managed checkout behavior. A blanket refusal fails the positive controls.

## Implementation plan

1. **L1 · Capture both failures.** Add local probe/open pairs to `case_open_refusals` and the onboarding fixtures. Compare command results and state snapshots with the original registration.
2. **L2 · Reconcile identity in one place.** Resolve supported defaults and overrides before lookup. Match kind, task or ticket, owner, resolved path, branch and target together. Validate the integration ref under the existing target rules before writes. Return a conflict with the differing fields on partial matches.
3. **L2 · Verify compatibility.** Exercise the cases above, including a fresh session reopening the same task. Run `python3 plugins/sdlc/scripts/lanes.py selftest --shard 4/4` to check other open and close paths. Document the conflict behavior.

Use only disposable local fixtures, an isolated temporary root and stubbed external services.
