---
id: T-1421
issue: 812
title: "design: two ui-geometry commands do nothing and report success through a symlinked folder"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-28
---

## Goal
A command of `ui-geometry` never ends with success without having checked anything.

## Repro
1. Make a symlink to the folder of the skill.
2. Run `node <symlink>/scripts/neighbours.mjs <page>` and look at the exit code.

## Expected
The same output and exit code as through the real path.

## Actual
It prints nothing and exits 0, which reads as "every pair holds". Observed in the check of T-1375.

## Context
`plugins/design/skills/ui-geometry/scripts/neighbours.mjs:198` and, older, `conditions.mjs:260` compare the started file with their own address without resolving links. `derive.mjs` and `fit.mjs` compare with `realpathSync`.

## Acceptance criteria
- [ ] 1. Both commands give the same output and exit code through a symlinked folder as through the real one. The cases fail before the fix.
- [ ] 2. The scripts of the design plugin are searched for the same guard. Each other place is repaired, or listed with the reason why not.

## Constraints
- Files: `plugins/design/skills/ui-geometry/scripts/**`
- Shared: `changelog.d/**`, `plugins/design/changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Pull request #860, commit 017d2c922, passed the independent check named there, and is on main in b70f5e2ce. The merged tree passed 134 fast and 29 design checks.) · verifier: none · base: none
- Changed: see commits
- Commits: none
