---
id: T-1760
issue: 1526
title: "Test repositories do not tidy themselves in the background while a test writes to them"
type: bug             # feature | bug | chore | spike | idea
status: ready     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-02
---

## Goal
A test never fails because Git repacked its small repository at the same moment.

## Intent
- Do: Find the tests that make a Git repository and run commands that start `git maintenance run --auto --detach`. Switch that off in one shared way, and prove it with a trace.
- Non-goals: Changing the Git settings of a user, or of a repository the tools work in.
- Done when: the criteria below hold.

## Context
On a Mac with Git 2.54 `scripts/test_join_prs.py` failed once with `unable to create temporary file: Invalid argument` in `git add`. A trace showed a detached `maintenance run --auto` that started `repack -d` in the test repository. It removes empty folders under `.git/objects` while the next `git add` writes there. That test is repaired with `maintenance.auto false` and `gc.auto 0`. `scripts/test_land_batch.py`, `plugins/sdlc/scripts/gate_lock.py` and `plugins/sdlc/scripts/fanout.py` each have their own way. Others have none. Put one short entry under "Change list entry" in the pull request when the guidance file of the plugin is outside your files. Name the exact command of a new test in the pull request when its list stands outside your files, and the maintainer adds it when joining.

## Acceptance criteria
- [ ] 1. A list in the PR names each test that makes a repository and whether a trace (`GIT_TRACE2_EVENT`) shows a detached maintenance run in it.
- [ ] 2. After the change no listed test starts one. A check finds a new test that does.
- [ ] 3. Code that runs in a real project keeps its behavior, and a test of `fanout.py` shows that.
- [ ] 4. The shared way holds no setting of the person who runs the tests.

## Constraints
- Files: `scripts/test_*.py`, `plugins/sdlc/scripts/**`, `plugins/*/skills/*/scripts/test_*.py`
- Shared: `changelog.d/**`
