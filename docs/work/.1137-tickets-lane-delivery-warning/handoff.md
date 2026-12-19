---
id: T-1137
issue: 337
title: "ticket: exclude lane records from delivery warnings"
type: bug             # feature | bug | chore | spike | idea
status: done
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

## Outcome

2026-12-19 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 2f68005acbfa
- Changed: see commits
- Commits: 47e888e T-1137: tickets excludes lane records from delivery warnings; 6698c22 T-1137: record lane T-1137-t1137
- Check: 1 Regression tests reproduce the false positive before the fix; registration or cleanup alone gives...: pass
- Check: 2 Genuine delivery then bookkeeping reports the newest genuine SHA once; similar wording in real wo...: pass
- Check: 3 Closed, dropped, successor and unmerged-branch behavior intact; check does not change fixture ref...: pass
- Check: 4 Ticket skill documents the exception; selftests and plan checks pass: pass
- Follow-up: note: plan step 1 gate 1 selftest reproduces the failure before the fix... -> notes.md
- Follow-up: note: plan step 1 gate 2 exact eligible SHA and single warning, no... -> notes.md
- Follow-up: note: plan step 2 gate 1 tickets and lanes selftests pass, emitted... -> notes.md
- Follow-up: note: plan step 2 gate 2 check.sh --changed, prompt_lint... -> notes.md
- Follow-up: note: plan step 2 read-only comparison on the historical example T-1128... -> notes.md
- Follow-up: note: lookalike control: the selftest case similar commits T-NNNN: record... -> notes.md
