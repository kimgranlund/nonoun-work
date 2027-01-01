---
id: T-1643
issue: 1289
title: "sdlc: the time budget says how much of the time was waiting"
type: feature        # feature | bug | chore | spike | idea
status: ready     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A person who is asked to approve more time sees what the time was spent on.

## Intent
- Do: Print in the refusal of `time budget:` and in `dispatch.py status` how much of the used time the role waited in the queue of the checks, where the records show it.
- Non-goals: A higher limit, or leaving waiting time out of the sum: that would loosen the limit and needs the maintainer.
- Done when: the criteria below hold.

## Context
On 31 December a ticket was refused with 184 of 120 minutes. A good part was waiting for a free computer, but nobody could say how much, so the question to the maintainer was vague. Start after the ticket about the list of finished agents, because both change `dispatch.py`.

## Acceptance criteria
- [ ] 1. The refusal names used, allowed and waited minutes. The decision itself is the same as before for every recorded case.
- [ ] 2. Time without a record is called unknown, never zero.
- [ ] 3. Two waits at the same time count once.
- [ ] 4. A case with a wait, one without and one with a broken record.

## Constraints
- Files: `plugins/sdlc/scripts/dispatch.py`, `plugins/sdlc/scripts/gate_lock.py`
- Shared: `changelog.d/**`
