---
id: T-1388
issue: 768
title: "sdlc: a session can book a quiet time on the computer"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-27
branch: lane/T-1388-t1388
worktree: ../nonoun-work.wt/T-1388-t1388
---

## Goal
A session can book a quiet time on the computer.

## Intent
- Do: a booking in `gate_lock.py`: who needs the computer quiet, from when to when, and why.
- Non-goals: stopping running programs; measuring; a service that runs all the time.
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/skill-improvements.md`, accepted on 2026-12-27. Source: #708. 4 of 9 projects asked for it, although it was not on our list. In one, no test could run for two hours. `gate_lock.py` already is one queue per person and computer, across all projects, with a limit for the load. A booking binds only programs that start through it, and the text has to say so.

## Acceptance criteria
- [ ] 1. Commands to book, list and release a quiet time, with a name, a reason, a start and an end. An end is required and has an upper limit.
- [ ] 2. While a booking is active, no new heavy job starts, apart from those of the session that booked. A waiting job prints who booked and until when.
- [ ] 3. A booking waits for jobs that already run and says which. It stops nothing.
- [ ] 4. A booking whose end has passed counts for nothing. A computer that was restarted or asleep does not leave a stale one.
- [ ] 5. A command for people and for tools without this plugin prints the same list in plain text.
- [ ] 6. Selftest cases: overlap of two bookings, end passed, own job, waiting job, job already running, damaged file. Each rule is red alone when removed. Everything else in the queue behaves as before.

## Constraints
- The skill works beside what a project already has: it reads the project's own list or check where there is one, and it says what it did not look at.
- Tests use `SDLC_GATE_DIR` and never the real queue of the computer.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/gate_lock.py`, `docs/specs/sdlc/gate-lock-admission.md`
- Shared: `changelog.d/**`, `plugins/sdlc/AGENTS.md`, `docs/references/sdlc-internals.md`

## Outcome

2026-12-27 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: fbae6754cc78
- Changed: see commits
- Commits: 5c11acb T-1388: book the computer for a measurement or a release; ea018d9 T-1388: record lane T-1388-t1388
- Check: 1 Commands to book, list and release a quiet time, with a name, a reason, a start and an end. An en...: pass
- Check: 2 While a booking is active, no new heavy job starts, apart from those of the session that booked. ...: pass
- Check: 3 A booking waits for jobs that already run and says which. It stops nothing: pass
- Check: 4 A booking whose end has passed counts for nothing. A computer that was restarted or asleep does n...: pass
- Check: 5 A command for people and for tools without this plugin prints the same list in plain text: pass
- Check: 6 Selftest cases: overlap of two bookings, end passed, own job, waiting job, job already running, d...: pass
- Follow-up: fix-now: changelog.d/T-1388.md:3 says no job of another session starts from... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/gate_lock.py:703 lets any session that passes... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/gate_lock.py:138 sets the 4 h limit and the 7... -> notes.md
- Follow-up: decide: the handoff Constraints line about reading a project's own list or... -> notes.md
- Follow-up: note: the load cap still applies to the booker: with max_load 16 and load... -> notes.md
