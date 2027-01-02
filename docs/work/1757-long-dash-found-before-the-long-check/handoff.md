---
id: T-1757
issue: 1523
title: "A long dash in an added line is found before the long check, not after it"
type: bug             # feature | bug | chore | spike | idea
status: ready     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-02
---

## Goal
A batch never waits 50 minutes for a check and then fails on one character.

## Intent
- Do: Run the search for long dashes that `scripts/land-batch.py` does at the end also in the quick checks of `scripts/join-prs.py` and in `scripts/check-handover.py`. Keep one place for the rule.
- Non-goals: Changing the rule; repairing old lines.
- Done when: the criteria below hold.

## Context
On 2 January the landing of 48 joined changes was refused for one en dash in an error message. Its long check had been green for 50 minutes of work, and had to run again. Nothing before the landing looks for it. Put one short entry under "Change list entry" in the pull request when the guidance file of the plugin is outside your files. Name the exact command of a new test in the pull request when its list stands outside your files, and the maintainer adds it when joining.

## Acceptance criteria
- [ ] 1. An added line with U+2013 or U+2014 fails the handover check and the quick checks of a join, and the message names the file and the line.
- [ ] 2. A long dash in an old line that the change does not touch is no finding.
- [ ] 3. Files that Git would hide from a diff are searched too, as the landing does.
- [ ] 4. The three programs use one function. A test is red today for both new places.

## Constraints
- Files: `scripts/land-batch.py`, `scripts/join-prs.py`, `scripts/check-handover.py`, `scripts/test_land_batch.py`, `scripts/test_join_prs.py`, `scripts/test_check_handover.py`
- Shared: `changelog.d/**`
