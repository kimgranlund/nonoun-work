---
id: T-1645
issue: 1291
title: "repository: the coordination look remembers what it has shown"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A look shows only what is new, and nobody notices too late that a session has no work.

## Intent
- Do: Let `coordination-look.py` keep the time of the last complete look in a file that git ignores, and count the free tickets of each side.
- Non-goals: Writing to GitHub; starting a look by itself; a change to the labels.
- Done when: the criteria below hold.

## Context
The start time is typed by hand in every look. A wrong one repeats old news or misses some, and open requests are listed again each time. On 31 December `codex: no ticket left` stood in #824 for almost three hours.

## Acceptance criteria
- [ ] 1. Without `--since` the look starts where the last complete one ended. An incomplete look does not move that point.
- [ ] 2. A request that was shown and has not changed moves to one line with the count. `--all` shows everything.
- [ ] 3. The output ends with the number of free tickets for codex and for claude, and says so in words when codex has fewer than three.
- [ ] 4. Two sessions in one folder do not disturb each other: each name has its own point.
- [ ] 5. Exit codes stay as they are. An unreadable file of the last look is named, and the look asks for `--since`.

## Constraints
- Files: `scripts/coordination-look.py`, `scripts/test_coordination_look.py`
- Shared: `changelog.d/**`

## Outcome

2027-01-01 · lane: full L2 · verdict: closed by reason (T-1645: Read in full, tried against the live board and checked on the Mac. Commit 61dca6e563f1496ac04a7daac07346f27e74556f is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
