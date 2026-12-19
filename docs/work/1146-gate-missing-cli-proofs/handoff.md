---
id: T-1146
issue: 346
title: "bug: sdlc: fail when an app-as-cli proof disappears"
type: bug             # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1146-t1146
worktree: ../nonoun-work.worktrees/T-1146-t1146
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
budget_usd: 30
---

## Goal
Make a missing app-as-cli proof fail its owning gate when dev-tools is present. Keep a standalone SDLC installation usable.

## Context
Follow-up to #340, #325 and #326. [The gate](https://github.com/kimgranlund/nonoun-work/blob/fde9f61d2/plugins/sdlc/scripts/check.sh#L121-L126) registers each job only if its proof file exists. Deleting the file drops the very job intended to protect it.

## Reproduction
1. Use a clean disposable clone of v1.0.59.
2. Move `plugins/dev-tools/skills/app-as-cli/scripts/recording_proof.py` outside the checkout.
3. Run `bash plugins/sdlc/scripts/check.sh --changed HEAD`.
4. Run `python3 scripts/check-packaging.py` separately.

## Expected and observed
The gate should fail and name the missing proof. It printed `nothing to check (base HEAD)` and exited 0. Packaging failed on a broken reference. That link check is incidental coverage.

## Acceptance criteria
- Deleting either proof individually fails the changed-path gate and identifies the missing path. The fast and full job lists cannot silently omit the required job.
- A standalone SDLC installation without dev-tools passes the relevant controls. An unrelated non-SDLC edit does not trigger these jobs.
- Restore each proof and show its job passes. Keep the packaging check intact.
