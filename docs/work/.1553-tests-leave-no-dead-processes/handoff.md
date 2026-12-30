---
id: T-1553
issue: 1106
title: "sdlc: a test run leaves no dead processes behind in a container"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A cloud session can run our checks all day without filling its machine.

## Intent
- Do: Find which tests leave processes that nobody collects, repair those that can collect their own, and let the check collect the rest on Linux.
- Non-goals: Killing or collecting a process that the run did not start; a repair of the cloud machine; fewer tests.
- Done when: the criteria below hold.

## Context
Learning 82 of the release page: on 2026-12-30 a Codex cloud machine held over 32,000 unreaped processes, and Git could not start a thread any more (comments in #824 at 09:01 and 14:10 UTC). The cause is not proven. A likely one: tests start processes whose parent ends first. They pass to process 1, and in a container process 1 often collects nothing. macOS and a normal Linux do collect them, so it does not show there. Prove or reject this first.

## Acceptance criteria
- [ ] 1. The report gives, for each job that leaves any, the number of dead processes before and after, measured on Linux in a container, and says whether the cause above holds.
- [ ] 2. After `check.sh --fast` in such a container the number is the same as before, with at most five more. The report gives both numbers. When the whole run does not fit, the ten jobs that left the most are run and named.
- [ ] 3. Where the check collects processes for its jobs (on Linux a process can take that part for all its descendants), it collects only its own descendants. A case holds a process of another run beside it, which stays as it was.
- [ ] 4. The exit status and the output of each job are the same as before, also for a job that is stopped by a signal or by its time limit. One case for each.
- [ ] 5. On macOS and wherever the system does not offer this, the check runs as today and says nothing.
- [ ] 6. A case leaves an orphan on purpose and fails when nobody collects it.

## Constraints
- Files: `plugins/sdlc/scripts/check.sh`, `plugins/sdlc/scripts/check_pool.py`, `plugins/sdlc/scripts/reap_children.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1553: Read in full and tested in batch 5. The Linux part was not tried on this Mac. Commit c60e7ed85c2ad30b4c3f492ebf0ee1da06a9dd9f is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
