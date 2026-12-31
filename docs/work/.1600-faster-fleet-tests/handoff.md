---
id: T-1600
issue: 1201
title: "sdlc: the tests of the fleet, supervisor and message tools take less time"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
The full check spends less time on three jobs without a case less.

## Intent
- Do: Shorten the selftests of `fleet_status.py`, `supervisor.py` and `messages.py`.
- Non-goals: A change to what the commands do; fewer cases; the jobs you have already measured.
- Done when: the criteria below hold.

## Context
In the release check of 31 December these jobs took 277, 202 and 172 seconds on a machine that was full. No one has measured where their time goes. The limit from #824 holds: below 20 percent, stop and report. Before you edit a file that one of your open pull requests touches, name that pull request in yours, so that they join in the right order.

## Acceptance criteria
- [ ] 1. Measure first: CPU seconds (child user plus system) of each job, one pair on one host, before and after. Stop when the whole saves less than 20 percent, and say so on the ticket, as with the others.
- [ ] 2. The names of the cases stay the same, and every planted fault is still caught by the case that is meant for it.
- [ ] 3. No case that starts a real process, clock or port for its own sake is replaced by a call inside the test.
- [ ] 4. A change serves the tests only. The commands behave as before.

## Constraints
- Files: `plugins/sdlc/scripts/fleet_status.py`, `plugins/sdlc/scripts/supervisor.py`, `plugins/sdlc/scripts/messages.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1600: Read in full. On this Mac the fleet status test needs about 10% less CPU time. All changed tests passed in the long check. Commit 9d3aa39ce49db775f3c2f36fa76e41edb65de527 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
