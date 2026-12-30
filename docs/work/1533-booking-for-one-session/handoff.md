---
id: T-1533
issue: 1051
title: "sdlc: booked quiet time belongs to the session that booked it"
type: feature        # feature | bug | chore | spike | idea
status: ready     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A release that booked the computer is not joined by another session.

## Intent
- Do: let only the booking session start work in its time.
- Non-goals: the limits of four hours and seven days, which stay; work that does not use the queue.
- Done when: the criteria below hold.

## Context
Decided by the maintainer on 2026-12-30, on the review of the open choices (#1031, `docs/reports/2026-12-30-open-choices.md`, question 5): "Only who booked it (Recommended)". `quiet_own()` in `gate_lock.py` also lets in any run that names the number, and a waiting job of another session prints that number (note 2427).

## Acceptance criteria
- [ ] 1. A run of another session that names the number waits like every other, and its line says that only the session that booked may use the time.
- [ ] 2. The jobs of helpers in the same session start as today.
- [ ] 3. A shell without a session id can still book. For such a booking the number is the only proof, so it is printed once to who booked and in no line or list that others see.
- [ ] 4. A run that was let in under the old rule before an update is not stopped.
- [ ] 5. `quiet` in the help and in the references says the same. Each rule has a case that is red without it.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/gate_lock.py`, `docs/specs/sdlc/gate-lock-admission.md`
- Shared: `changelog.d/**`, `plugins/sdlc/references/while-work-runs.md`, `docs/references/sdlc-internals.md`
