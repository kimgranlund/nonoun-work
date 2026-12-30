---
id: T-1561
issue: 1123
title: "dev-tools: compare and replace keys without showing them, and set up Google Analytics"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
Somebody can see which projects share a key and replace one without a key on the screen, and gets from no property to a first dashboard step by step.

## Intent
- Do: Bring the two parts of #1118 into dev-tools, with their changelog entry.
- Non-goals: Reading or changing a real key or account as part of this ticket; the skill for domains (#823); Windows.
- Done when: the criteria below hold.

## Context
#1118 was built by another Claude session. On 2026-12-30 the maintainer was asked whether it should go in and answered: "Yes, merge it (Recommended)". That covers the merge, not a release.

## Acceptance criteria
- [ ] 1. Both parts are on main as reviewed at `d9f3d840f45553d67313eae08f4c40c934ef4ab8`, and the job `dev-tools-cloudflare-worker-keys` passes in the check of the batch.
- [ ] 2. dev-tools has a changelog entry for both parts.
- [ ] 3. The total of the visible descriptions of dev-tools stays within its limit.

## Constraints
- Files: `plugins/dev-tools/skills/cloudflare-worker/**`, `plugins/dev-tools/skills/google-analytics/**`
- Shared: `changelog.d/**`, `plugins/dev-tools/AGENTS.md`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (PR #1118 at d9f3d840f, read in full, 23 tests passed on Python 3.9.6, merged with 754c3687e after the long check of batch 5. The maintainer approved the merge.) · verifier: none · base: none
- Changed: see commits
- Commits: none
