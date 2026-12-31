---
id: T-1567
issue: 1135
title: "sdlc: the tests of tickets.py take much less time"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A landing and a long check wait less, with the same faults found.

## Intent
- Do: Speed up the selftest of `tickets.py`.
- Non-goals: Fewer or looser cases; more jobs at once; a change to what the scripts do; a change to `check.sh`.
- Done when: the criteria below hold.

## Context
The job `tickets` took 1,397 seconds in the long check of batch 4 on 2026-12-30, on a busy machine with 20 cores. It is the slowest job without parts. The questions of #996 fit here too: how often a folder is copied, a Python or a shell started, or a Git repository made.

## Acceptance criteria
- [ ] 1. A profile first, for each job: where the time goes, in seconds for copying, starting programs, starting Git and the cases themselves.
- [ ] 2. The sum of processor time of the job is at most 60 percent of today, measured before and after on the same machine with nothing else running, three times each. If less is possible without a weaker test, the pull request says what stands in the way and what it reached.
- [ ] 3. No case is lost: the list of case names before and after is compared, and each case that was joined or moved is named. For ten rules picked across the files, taking the rule out still turns the same case red as before.
- [ ] 4. No case shares changed state with another. Running the cases in another order gives the same results.

## Constraints
- Files: `plugins/sdlc/scripts/tickets.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1567: Read in full, joined with twelve others, and green in 178 jobs and 27 design checks. Commit a52a31fb9346c99b3252d593baf94215e31886a7 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
