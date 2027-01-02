---
id: T-1701
issue: 1405
title: "all: a program that ended by itself a moment ago does not turn its stop into an error on a Mac"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-01
---

## Goal
A run that was about to be stopped and ended by itself reports its own result, not an error of the stop.

## Intent
- Do: Every place that ends a process group treats "not permitted" for a group whose leader has ended like "no such process". A group whose leader still runs and that really may not be ended stays an error, or the function falls back to ending the one process, as it does today.
- Non-goals: A new common module across plugins; a change to who may be ended or to the waiting times; the reading of a group with signal 0 where it already handles both errors.
- Done when: the criteria below hold.

## Context
Seen on 1 January in a full run on a Mac: `run-eval-attempt.py` line 47 ended with `PermissionError: [Errno 1] Operation not permitted`, although `poll()` a moment before said that the program still ran. Nine repeats alone were green, so it is a race. On a Mac `killpg` answers EPERM when the group holds only ended processes that nobody has collected yet. Linux answers without an error there. `solo_run.py` and `supervisor.py` already handle both errors. These do not, or only in part: `steps.py`, `run_lifecycle.py`, `codex_exec.py`, `check_app.py`, `owned_servers.py`, `release-check-local.py`, `check_skill_independence.py`, `check-handover.py` and `run-eval-attempt.py`.

## Acceptance criteria
- [ ] 1. The pull request lists every `killpg` in a program of this repository, with what it does on each of the two errors before and after.
- [ ] 2. For each repaired place a test replaces `killpg` with one that raises `PermissionError` after the leader has ended, and the run keeps its own result. The test is red without the repair.
- [ ] 3. One test per program shows that a leader which still runs is ended or reported, and never forgotten.
- [ ] 4. The tests run on Linux and need no Mac. The maintainer runs them on a Mac when joining.

## Constraints
- Files: `plugins/sdlc/scripts/steps.py`, `plugins/sdlc/scripts/steps_tests/**`, `plugins/sdlc/scripts/run_lifecycle.py`, `plugins/sdlc/scripts/lifecycle-selftest.py`, `plugins/sdlc/scripts/codex_exec.py`, `plugins/dev-tools/skills/app-as-cli/scripts/**`, `plugins/dev-tools/skills/port-zombie-sweep/scripts/**`, `plugins/design/skills/wireframe-review/scripts/**`, `scripts/release-check-local.py`, `scripts/check_skill_independence.py`, `scripts/check-handover.py`, `scripts/test_*.py`
- Shared: `changelog.d/**`, `plugins/design/changelog.d/**`

## Outcome

2027-01-02 · lane: full L2 · verdict: closed by reason (T-1701: The repair of ended programs was read and its test is green on the Mac. The folder search now also skips a sleeping network drive. Commit 33772bdd9fb1be1c20ba05cd5b1b4b194b97731d is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
