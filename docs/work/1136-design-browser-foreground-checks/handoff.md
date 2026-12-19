---
id: T-1136
issue: 336
title: "design: verify the browser suite in bounded foreground runs"
type: chore           # feature | bug | chore | spike | idea
status: claimed
size: L3
priority: P2
depends: [T-1120]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1136-t1136
worktree: ../nonoun-work.worktrees/T-1136-t1136
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
budget_usd: 60
---

## Goal
Allow a verifier with a limited foreground command window to finish the entire design browser suite and report a trustworthy combined result.

## Context
During #318 the [builder reported 30 checks passing in 901 seconds](https://github.com/kimgranlund/nonoun-work/issues/311#issuecomment-7863094787). The [independent verifier stopped at 600 seconds](https://github.com/kimgranlund/nonoun-work/blob/4ac2129/docs/work/NOTES.md#L1068) and reran selected checks. The foreground window belongs to that execution environment. The [release workflow](https://github.com/kimgranlund/nonoun-work/blob/4ac2129/.github/workflows/release-check.yml#L40-L63) already allows 45 minutes for the browser step.

## Intent
Provide a foreground-only way to split the registered browser checks, keep completed evidence across calls, retry interrupted work and verify exact coverage. Preserve the existing full invocation for release CI and uncapped hosts.

## Constraints
Read `plugins/design/AGENTS.md` and the foreground execution rule in `plugins/sdlc/agents/verifier.md`. Preserve the normal gate, scratch Playwright project, engine coverage, ownership of temporary servers, lock discipline and explicit omissions. Keep evidence outside the checkout. Do not detach work, bypass limits, weaken assertions, change global agent defaults or increase the release timeout.

## Acceptance criteria
- [ ] Full and partitioned runs use the same registered checks and engine combinations. No hardcoded expected count. The full invocation still works.
- [ ] A reproducible short-window control interrupts an otherwise healthy run. Separate foreground invocations complete the equivalent work. Retry only unfinished or failed checks for the same input.
- [ ] Missing, duplicate, failed, interrupted or stale evidence cannot produce an aggregate pass. Identify the exact check and recovery command. Distinguish an individual check exceeding the host limit from a suite exceeding it.
- [ ] Demonstrate on a real scratch Playwright installation, recording per-run time, exact coverage, final exit status and cleanup. Keep the ticket open if only simulated results are available.
- [ ] Document the workflow in design guidance and pass the repository gates named in the plan.
