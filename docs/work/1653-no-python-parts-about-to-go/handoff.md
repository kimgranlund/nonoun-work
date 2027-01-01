---
id: T-1653
issue: 1299
title: "repository: no script uses a part of Python that is about to go"
type: chore           # feature | bug | chore | spike | idea
status: ready     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A new Python version brings no surprise.

## Intent
- Do: Run every Python test with warnings about old parts as errors, and repair what shows.
- Non-goals: Dropping Python 3.9; changes only for style.
- Done when: the criteria below hold.

## Context
The tests pass on Python 3.9, 3.12 and 3.13, but warnings are not looked at. In T-1596, T-1607 and T-1603 three differences between versions reached users before a check saw them.

## Acceptance criteria
- [ ] 1. The pull request lists each warning with its file, the version that removes the part and the repair.
- [ ] 2. After the repair all Python tests pass with these warnings as errors, on the oldest and the newest version you have.
- [ ] 3. One check keeps it so. It says which packages of others are left out and why. A planted old part turns it red.
- [ ] 4. No result of a script changes.

## Constraints
- Files: `plugins/**/*.py`, `scripts/*.py`
- Shared: `changelog.d/**`, `plugins/*/changelog.d/**`
