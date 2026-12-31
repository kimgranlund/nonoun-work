---
id: T-1559
issue: 1120
title: "sdlc: a changed script also starts the tests of the shell scripts that use it"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A change to a Python script selects the jobs of every shell script that imports it, so a landing cannot miss a broken one.

## Intent
- Do: Widen the rule in `check_select.py` that today covers `lanes` only.
- Non-goals: Imports over several steps; scripts outside `plugins/sdlc/scripts/`; new jobs in `check.sh`; a faster check.
- Done when: the criteria below hold.

## Context
Seen on main on 2026-12-30: `migrate-worktrees.sh` imports `tickets` and `wtroot` from its embedded Python, but `python3 plugins/sdlc/scripts/check_select.py select plugins/sdlc/scripts/tickets.py` does not print `migrate-worktrees`, and the same for `wtroot.py`. The shell scripts are read for the name `lanes` only (T-1315). `run.sh` and `bench-summary.sh` import `order` and `results` the same way. A script without a job of its own needs none.

## Acceptance criteria
- [ ] 1. `check_select.py select plugins/sdlc/scripts/tickets.py` and the same call for `wtroot.py` print `migrate-worktrees`.
- [ ] 2. A change to `order.py` selects the job that tests `run.sh`. If that job is a full one, the fast selection stays without it and the report says so.
- [ ] 3. For every script in `plugins/sdlc/scripts/` the selection holds at least the jobs that it holds today. The pull request shows the comparison before and after.
- [ ] 4. A shell script that names a module only in a comment or in a text selects nothing. A test shows it, and each new rule has a test that fails without it.

## Constraints
- Files: `plugins/sdlc/scripts/check_select.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1559: The changed script now starts the tests of the shell scripts that use it; read in full, and all 154 selected jobs of the batch ran. Commit 2ef04284b07cdd215cd0ce54fa9d6063d7ed668a is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
