---
id: T-1137
issue: 337
title: "ticket: exclude lane records from delivery warnings"
type: bug             # feature | bug | chore | spike | idea
status: claimed
size: L2
priority: P1
depends: [T-1120]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1137-t1137
worktree: ../nonoun-work.worktrees/T-1137-t1137
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
budget_usd: 30
---

## Goal
Prevent the ticket checker from recommending closure based on an SDLC lane registration or cleanup commit. Keep useful delivery warnings for actual work on the default branch.

## Context
P1 follow-up to #318. [2fa91e8](https://github.com/kimgranlund/nonoun-work/commit/2fa91e8) recorded the lane for T-1120 and changed only the handoff and roadmap. [1aa8079](https://github.com/kimgranlund/nonoun-work/commit/1aa8079) delivered the implementation later. At `c6f8aa8`, the same false positive appeared for T-1128, T-1129, T-1132 and T-1133. The warning suggests a close-by-reason command that can bypass normal verification.

## Repro
1. Use a disposable Git fixture with a local ticket store and an open T-0002 as in the T-0528 tests in `plugins/sdlc/scripts/tickets.py`.
2. Commit the initial project on the default branch.
3. Register the lane in the fixture handoff and update its generated roadmap.
4. Commit those records with subject `T-0002: record lane T-0002-beta`. Leave the ticket open.
5. Run `python3 plugins/sdlc/scripts/tickets.py --root <fixture>/.sdlc check` from the source checkout, substituting the fixture path. Inspect the warning text as well as the return code.

## Expected
The administrative commit generates no delivery warning or suggested close command. A real eligible commit still produces a warning with its own SHA.

## Actual
The checker exited 0 and suggested closing live work. One observed diagnostic included `T-1128 is open but commit 525baf2 on origin/main starts with "T-1128:"` and `--reason "delivered in 525baf2"`.

## Constraints
Keep the existing read-only warning behavior and default-branch scope. Preserve valid documentation-only work. No change to live claims, existing history, lane commit generation or automatic ticket state.

## Acceptance criteria
- [ ] Regression tests reproduce the false positive before the fix. A registration or lane cleanup alone produces no delivery warning afterward.
- [ ] A genuine delivery followed by bookkeeping still reports the newest genuine SHA exactly once. Similar wording in real work stays eligible.
- [ ] Closed, dropped, successor and unmerged-branch behavior remains intact. The check does not change fixture refs, files or issue state.
- [ ] The ticket skill documents the exception. Ticket selftests and the checks in the plan pass.
