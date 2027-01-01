---
id: T-1639
issue: 1282
title: "sdlc: the queue test says why a Git call failed"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
When the test of the queue is red once and green again, the output names the reason.

## Intent
- Do: Let the test helpers of `gate_lock.py` print the command, the exit code and the error output of a Git call that fails, and look for a cause that the test itself brings.
- Non-goals: A repeat that hides the failure; a longer limit; a change to the queue.
- Done when: the criteria below hold.

## Context
On 31 December `gate_lock.py selftest` failed once on a Mac. In the case `job owner and behind branch` the last of 22 `git commit` calls ended with exit 128, and the test printed no reason. Repeats passed, and the same 22 commits in 570 new repositories did not fail. Possible and not tried: a lock left by a background `git gc --auto` or `git maintenance`, which a commit can start, or a removed folder.

## Acceptance criteria
- [ ] 1. A planted failure of a Git call in that case prints the command, the exit code and Git's own error text. The case fails on the code of today.
- [ ] 2. The test repositories start no background maintenance, shown by the settings and by a trace of the calls, or the pull request shows why that cannot be the cause.
- [ ] 3. The case runs 200 times on your machine at a load above the number of cores, and the result is in the pull request.
- [ ] 4. The other cases of `gate_lock.py` stay as they are, by name and number.

## Constraints
- Files: `plugins/sdlc/scripts/gate_lock.py`
- Shared: `changelog.d/**`

## Outcome

2027-01-01 · lane: full L1 · verdict: closed by reason (T-1639: Read in full and checked on the Mac with two other pull requests. Commit aa0f8daa36f74184564b51805da445475da606de is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
