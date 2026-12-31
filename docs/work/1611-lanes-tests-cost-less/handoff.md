---
id: T-1611
issue: 1224
title: "sdlc: the tests of lanes.py take less time"
type: chore           # feature | bug | chore | spike | idea
status: ready     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
The longest jobs of the full check end sooner without a case less.

## Intent
- Do: Shorten the cases of `lanes.py`, which run in the jobs `lanes-1` to `lanes-6` and more.
- Non-goals: A change to what the commands do; fewer cases; another split of the jobs; the other jobs.
- Done when: the criteria below hold.

## Context
In a full check on a busy Mac on 31 December, `lanes-1`, `lanes-4` and `lanes-6` took 2,063, 2,119 and 1,873 seconds. The next longest job took 811. So these alone set when the check ends. The other long jobs were shortened one by one, these were not. The limit from #824 holds: below 20 percent, stop and report. Pull requests #1190 and #1209 touch `lane_landing.py` and join first.

## Acceptance criteria
- [ ] 1. Measure first: CPU seconds (child user plus system) of all lanes jobs together, one pair on one host, before and after, and the ten slowest cases with what they spend their time on. Stop when the whole saves less than 20 percent, and say so on the ticket.
- [ ] 2. The names of the cases stay the same, and every planted fault is still caught by the case that is meant for it.
- [ ] 3. No case that starts a real process, clock, lock or repository for its own sake is replaced by a call inside the test.
- [ ] 4. A repository or set-up that several cases share is copied for each of them, so that no case sees what another one did. A run in reverse order passes.
- [ ] 5. A change serves the tests only. The commands behave as before.

## Constraints
- Files: `plugins/sdlc/scripts/lanes_tests/**`, `plugins/sdlc/scripts/lanes.py`
- Shared: `changelog.d/**`
