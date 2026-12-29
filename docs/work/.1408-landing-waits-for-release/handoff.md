---
id: T-1408
issue: 799
title: "sdlc: a finished ticket does not give up behind a release check"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-28
---

## Goal
A landing that waits behind a long job gets its turn without being started again.

## Intent
- Do: decide between a longer wait and a turn before the next long job, with the reason in the report, and build it.
- Non-goals: stopping a running release check; raising the capacity of the queue.
- Done when: the criteria below hold.

## Context
The maintainer chose "Ticket it" for learning 68 on the What shipped page on 2026-12-28. On 2026-12-28 the landing of T-1371 waited 1,800 s (`DEFAULT_TIMEOUT` in `plugins/sdlc/scripts/gate_lock.py`) behind the release check, which holds 6 of 10 units for up to an hour. It gave up and was started again by hand.

## Acceptance criteria
- [ ] 1. A landing behind a job that runs longer than 1,800 s lands without a second start. A case shows it with a short stand-in time.
- [ ] 2. A landing that can never be admitted still ends, and says who holds the queue and for how long.
- [ ] 3. While it waits it prints one line now and then, so nobody takes it for stuck.

## Constraints
- Files: `plugins/sdlc/scripts/gate_lock.py`, `plugins/sdlc/scripts/lane_landing.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L2 · verdict: closed by reason (Built by codex in PR #858, checked by nonoun-author at a4e73c983, merged with 5e95ab854. Read, and its test passes here.) · verifier: none · base: none
- Changed: see commits
- Commits: none
