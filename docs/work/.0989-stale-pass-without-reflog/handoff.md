---
id: T-0989
title: "fanout.py land bounds a main-checkout verifier pass when the lane branch has no reflog"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0989-t0989
worktree: ../nonoun-work.worktrees/T-0989-t0989
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
fanout.py land bounds a main-checkout verifier pass when the lane branch has no reflog.

## Intent
- Do:
  - First confirm on current main: `plugins/sdlc/scripts/fanout.py` `branch_born` (about line 2567) returns None when the lane branch keeps no reflog, and `branch_verdict` then accepts a main-checkout verifier pass of any age.
  - Give `branch_verdict` a bound that does not need the reflog, such as the committer time of the oldest commit on the branch that main does not contain; with no bound at all, ignore the main-checkout fallback rather than accept any pass.
  - Add a selftest case as its own case: a lane branch with its reflog removed and an old pass in the main checkout, and land refuses it. It must fail on the current code.
- Non-goals: no change to lane-copy or branch-committed results (T-0974 left them unchanged).
- Done when: the criteria pass.

## Context
- Left open by T-0974 (closed 2026-12-10). Its verifier noted: "plugins/sdlc/scripts/fanout.py:2567 branch_born returns None when the lane branch has no reflog, so the stale-pass bound is skipped in that case." Read T-0974's Outcome before changing the code it touched.
- Plugin rules and checks: `plugins/sdlc/AGENTS.md`.

## Acceptance criteria
- `python3 plugins/sdlc/scripts/fanout.py selftest` exits 0 (the check.sh shard jobs count), and the new case fails with the fix reverted (show the red run).
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0; `git diff --check` is clean.

## Constraints
- The failing test lands with the fix. No em dashes. No changelog, no version bump.

## Outcome

2026-12-10 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 2a5f94011c2d
- Changed: see commits
- Commits: d15006e T-0989: solo build; fec85e5 T-0989: record lane T-0989-t0989
- Check: 1 `python3 plugins/sdlc/scripts/fanout.py selftest` exits 0 (the check.sh shard jobs count), and th...: pass
- Check: 2 `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0; `git diff --check` is clean: pass
- Follow-up: note: plugins/sdlc/scripts/fanout.py the unsharded selftest exceeds 600s... -> notes.md
