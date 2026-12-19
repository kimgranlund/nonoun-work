---
id: T-1134
issue: 334
title: "code-projects: verify a live cross-account transfer"
type: chore           # feature | bug | chore | spike | idea
status: claimed        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1134-t1134
worktree: ../nonoun-work.worktrees/T-1134-t1134
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
budget_usd: 30
---

## Goal
Verify that a fresh session under a different Claude account can resume a synthetic project from the repository and an approved pickup prompt alone. Demonstrate recovery of unmerged work and protection of source-only information.

## Context
Follow-up to [PR #330](https://github.com/kimgranlund/nonoun-work/pull/330), merged in [ffd54b8](https://github.com/kimgranlund/nonoun-work/commit/ffd54b80cf523b7544a0c225899121cc228e70bc). Packaging, the existing plugin tests and a simulated handoff passed. We still lack evidence from a second authenticated account.

Read the implementation plan in this issue’s comments, `plugins/code-projects/AGENTS.md` and `plugins/code-projects/skills/transfer/SKILL.md`, especially steps 1–3 and 6–8. Use the accompanying `references/targets.md` and `references/pickup-prompt.md`. Record the skill revision actually tested.

## Intent
- Prepare a repeatable, operator-assisted trial using two distinct authorized accounts, a disposable synthetic repository and an unmerged branch without a PR.
- Run a failing control and a corrected handoff in independent target sessions. Compare observed results against a source-side answer key.
- Publish a sanitized evidence summary on this issue. Keep the live result separate from any preparatory checks.

## Constraints
The account holders handle sign-in. Use separate sessions without shared history, memory, local checkout or credential state. Record roles A and B only. Use existing approved test resources or obtain permission before creating or changing any. No production data, repository ownership transfer, account changes, live schedules, permission grants or target writes are required. Keep the source available. Never post credentials, private URLs, raw prompts, account identifiers, customer data or private memory.

## Acceptance criteria
- [ ] The operator attests to two distinct accounts and records the tested host, date, skill revision, fixture revision and target isolation method.
- [ ] Account A prepares the pickup using the actual skill. A synthetic source-only marker is absent from every shared file, shared commit and the pickup. The original private state remains intact.
- [ ] An intentionally incorrect required commit causes the target to report the mismatch and stop. A fresh session with the corrected prompt retrieves the exact branch commit and passes the fixture’s documented checks.
- [ ] All five step 7 questions are answered without coaching. Cite the evidence for each answer, including actual target command results.
- [ ] Record permissions and capabilities left untested, source preservation and cleanup. If either account, required access or live evidence is missing, record the blocker and keep the ticket open. A simulation cannot close it.
