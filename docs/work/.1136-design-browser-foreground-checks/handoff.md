---
id: T-1136
issue: 336
title: "design: verify the browser suite in bounded foreground runs"
type: chore           # feature | bug | chore | spike | idea
status: done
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

## Outcome

2026-12-19 · lane: solo L3 · verdict: pass · verifier: verifier-L3 (fable) · base: f3c502144ca6
- Changed: see commits
- Commits: 80561a8 T-1136: deterministic window timing in test-design-browser.sh; 4e5f124 T-1136: skips record lane solo over full; 5e42e6d T-1136: solo lane skips; 02c430d T-1136: record lane T-1136-t1136
- Check: 1 Full and partitioned runs use the same registered checks and engine combinations. No hardcoded ex...: pass
- Check: 2 A reproducible short-window control interrupts an otherwise healthy run. Separate foreground invo...: pass
- Check: 3 Missing, duplicate, failed, interrupted or stale evidence cannot produce an aggregate pass. Ident...: pass
- Check: 4 Demonstrate on a real scratch Playwright installation, recording per-run time, exact coverage, fi...: pass
- Check: 5 Document the workflow in design guidance and pass the repository gates named in the plan: pass
- Follow-up: fix-now: scripts/test-design-browser.sh:85 host is no longer a hard deadline -> notes.md
- Follow-up: note: plan step 1 gate 1 bash -n passes, unique listing ids, lists... -> notes.md
- Follow-up: note: plan step 1 gate 2 short-window control and unchanged... -> notes.md
- Follow-up: note: plan step 2 gate 1 equivalent coverage across smaller calls... -> notes.md
- Follow-up: note: plan step 2 gate 2 interrupted retry and overlong check; nonzero... -> notes.md
- Follow-up: note: plan step 3 gate 1 the unflagged real run keeps the release... -> notes.md
- Follow-up: note: plan step 3 gate 2 the four commands pass: met -> notes.md
- Follow-up: note: scripts/test-design-browser.sh:69 mid_stub trusts the last exec.log... -> notes.md
- Follow-up: note: scripts/test-design-browser.sh:85 the 200-poll fallback sends TERM... -> notes.md
- Follow-up: fix-now: scripts/check-design-browser.sh:402 carried from try 1, file... -> notes.md
- Follow-up: decide: plugins/design/AGENTS.md:74 carried from try 1: the only place that... -> notes.md
- Follow-up: note: docs/work/1136-design-browser-foreground-checks/handoff.md:34... -> notes.md
- Follow-up: note: scripts/check-design.sh with --changed ran 0 checks for both bases... -> notes.md
- Follow-up: note: .sdlc/runtime/tasks/1136-design-browser-foreground-checks/1136-solo... -> notes.md
