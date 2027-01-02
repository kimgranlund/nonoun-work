---
id: T-1745
issue: 1498
title: "ui-iconographer: curves and the limit for drift are tested with more than one shape"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-02
---

## Goal
A wrong curve or a moved limit is noticed by a test.

## Intent
- Do: Add cases for curves that are not half circles, and cases just below and just above each limit of the comparison.
- Non-goals: New limits; a new way of comparing; a new dependency.
- Done when: the criteria below hold.

## Context
The tests of arcs use half circles only. The limits `drift` and `near` in `scripts/icon-drift.mjs` (about line 107) can move without a red test. Found in the review of #1469 and #1470. Build on #1470, which holds #1469, until both are in main. Put one short entry under "Change list entry" in the pull request when the guidance file of the plugin is outside your files. Name the exact command of a new test in the pull request when its list stands outside your files, and the maintainer adds it when joining.

## Acceptance criteria
- [ ] 1. Arcs with unequal radii, a turned axis, the long way round and both directions are compared with numbers worked out another way, and the pull request names that way.
- [ ] 2. For each limit one case below and one above it. Moving the limit by a tenth turns at least one red.
- [ ] 3. For five planted faults in the curve code a test turns red, and the pull request lists them.
- [ ] 4. `node --test evals/proof.test.mjs` and the other checks of the skill pass, and the approved drawings keep their hashes.

## Constraints
- Files: `plugins/design/skills/ui-iconographer/scripts/icon-drift.mjs`, `plugins/design/skills/ui-iconographer/scripts/icon-curves.mjs`, `plugins/design/skills/ui-iconographer/scripts/icon-geometry-vector.mjs`, `plugins/design/skills/ui-iconographer/references/icon-drift.md`, `plugins/design/skills/ui-iconographer/references/icon-curves.md`, `plugins/design/skills/ui-iconographer/evals/**`
- Shared: `plugins/design/changelog.d/**`

## Outcome

2027-01-02 · lane: full L2 · verdict: closed by reason (T-1745: Icon tests catch wrong arc directions and changed limits for drift and resemblance. Commit 4b0d6d29c9031f8fd46aa3d7eaa88a3c1ba47df9 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
