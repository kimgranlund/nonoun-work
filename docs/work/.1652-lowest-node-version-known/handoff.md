---
id: T-1652
issue: 1298
title: "repository: the lowest Node version is known, stated and checked"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A person with an older Node reads what is missing, and sees no strange error.

## Intent
- Do: Find the lowest version that the scripts of the plugins need, state it in one place per plugin and test it, as #1278 does for Git.
- Non-goals: Support for versions that Node itself no longer repairs; new packages.
- Done when: the criteria below hold.

## Context
The checks here run on Node 22, and yours on 24. No plugin says which version its scripts need. A script that uses a newer function ends with an error that names the function only.

## Acceptance criteria
- [ ] 1. A table names for each plugin the lowest version and the function that sets it, found by running the tests with real older versions.
- [ ] 2. The skills that start a Node script say the version once, at the place where the reader starts it.
- [ ] 3. The scripts that a user starts directly end with one clear line on an older version. The rule stands in one shared place, or the pull request says why not.
- [ ] 4. A check finds a new function that is above the stated version. A planted one turns it red.

## Constraints
- Files: `plugins/*/README.md`, `plugins/*/skills/**/scripts/*.mjs`, `scripts/test_node_limits.mjs`
- Shared: `changelog.d/**`, `plugins/*/changelog.d/**`

## Outcome

2027-01-01 · lane: full L2 · verdict: closed by reason (T-1652: The long check is green on a Mac including the browser checks, and the Node version test now starts for every change in the other six plugins. Commit a8d6c6c5ba46920242853d715264e7d88a6b57d8 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
