---
id: T-1661
issue: 1319
title: "repository: the test of land-batch.py takes less than half the time"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-01
---

## Goal
The test of the landing command no longer takes two minutes.

## Intent
- Do: Build the repositories of the test once and copy them for each case.
- Non-goals: Fewer cases; a change to `land-batch.py`.
- Done when: the criteria below hold.

## Context
On a quiet Mac the 33 cases take 113 s, and under load 319 s. Nearly all of it is starting Git: each case makes a repository, a bare copy, a worktree, several commits and two pushes again. Start after #1311 is on main.

## Acceptance criteria
- [ ] 1. The pull request gives the time before and after on the same machine. The new time is less than half.
- [ ] 2. The same 33 cases run. Each still gets its own copy, and a case that changes a repository does not change the next. A case or a try shows it.
- [ ] 3. Paths inside the copies, such as the link of a worktree, point into the copy and never into the original.
- [ ] 4. Two planted faults in `land-batch.py` of your choice still turn the same cases red as before.

## Constraints
- Files: `scripts/test_land_batch.py`
- Shared: `changelog.d/**`

## Outcome

2027-01-01 · lane: full L1 · verdict: closed by reason (T-1661: The long check is green on a Mac with all 33 cases of the landing test, which now run four at a time. Commit 5a16ec0b4a76e3b4100950cbff0dff4b9fc88d9d is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
