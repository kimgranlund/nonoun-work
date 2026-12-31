---
id: T-1613
issue: 1226
title: "brand-design: the date of a stamp is read alike in every Python version"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A stamp that passes on one machine passes on all.

## Intent
- Do: Close the last difference from your table in T-1607: `stamped_at` in `scripts/brand_stamp.py`.
- Non-goals: New date forms; a change to a stamp that exists.
- Done when: the criteria below hold.

## Context
Python 3.9 refuses `20261231` and `2026-W53-4` there, and 3.13 accepts them. The file was outside the paths of T-1607 (#1212). brand-design must work alone, so it cannot import a helper of another plugin.

## Acceptance criteria
- [ ] 1. `stamped_at` accepts `YYYY-MM-DD` and refuses every other form in Python 3.9 or 3.10 and in 3.13.
- [ ] 2. A stamp that the plugin writes today still passes.
- [ ] 3. A case is red without the repair on Python 3.13.
- [ ] 4. A search in `plugins/brand-design` and `plugins/rsi` for other readers of dates is in the pull request, with a verdict for each.

## Constraints
- Files: `plugins/brand-design/scripts/**`
- Shared: `changelog.d/**`

## Outcome

2026-12-31 · lane: full L1 · verdict: closed by reason (T-1613: Read in full. The brand stamp check passed here. Commit 79e19eca7d34966c66b8858ed91aa0e81532172b is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
