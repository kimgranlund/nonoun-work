---
id: T-1127
issue: 326
title: "app-as-cli: verify stale targets and late replies"
type: chore           # feature | bug | chore | spike | idea
status: claimed        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1127-t1127
worktree: ../nonoun-work.worktrees/T-1127-t1127
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
budget_usd: 30
---

## Goal
A runnable synthetic host demonstrates that an operation stays bound to the selected target and a stale completion cannot undo newer work.

## Context
Follow-up to #291 and #302 (T-1111). `plugins/dev-tools/skills/app-as-cli/references/language.md` allows reads based on identity but its out-of-order example rejects a read after the revision changes. Resolve the distinction between starting a read and accepting its result. The original closing checks covered guidance only.

Read `plugins/dev-tools/AGENTS.md` and the implementation plan in this issue’s comments. Keep examples synthetic and project-neutral.

## Constraints
Keep permission policy and durable recording out of scope. Use deterministic synthetic documents and pending operations. Leave installed-host and frame-message verification with #305 and #306.

## Acceptance criteria
- Select the second of two same-URL documents and prove only its marker is read. Exercise deletion, navigation, replacement under the same selector, a tab switch and a fresh-session replay.
- Deliver a delayed read after a newer write. Reject it with `stale_target` and preserve the newer result. A rejected action produces no extra mutation, undo step or silent handle replacement.
- Run the same assertions against a faulty host that re-resolves the selector and against one that accepts a stale completion. Report the distinct failed assertions and the passing corrected run.
- Link the runnable example from the relevant skill reference. Record the exact commands, observed results, failing control and any remaining unverified behavior for independent review.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.
