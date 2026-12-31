---
id: T-1604
issue: 1207
title: "sdlc: a process that has ended but is still listed does not count as running"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A run, a booking or a session is not held by a process that ended.

## Intent
- Do: Let the liveness tests of the sdlc scripts tell an ended process from a running one.
- Non-goals: A process started for each look of a waiting job; a new dependency; a change to what happens after a process counts as ended.
- Done when: the criteria below hold.

## Context
`os.kill(pid, 0)` also succeeds for a process that has ended while its parent has not collected it. On Linux such an entry can stay for a long time, and codex counted more than 32,000 of them on its machine on 30 December. The second Linux check of 1.0.100 went red because a test made this mistake (repair: `ad16a4c5f`). `gate_lock.py` already tells the two apart (`pid_start`), without a `ps` for each look. The bare call stands in `dispatch.py`, `solo_run.py`, `supervisor.py`, `fleet_status.py`, `wtroot.py`, `report.py`, `fanout.py` and `traces/detectors/escalation.py`. Your ticket #1201 works on `supervisor.py` and `fleet_status.py`: start this one after it.

## Acceptance criteria
- [ ] 1. A table lists each of these places, what it decides, and whether an ended process can really reach it. A place that cannot is left alone.
- [ ] 2. Where it can, an ended process counts as ended on Linux and on macOS. An answer that the system refuses to give counts as running, as today.
- [ ] 3. A reused process number is handled no worse than today, shown by the present cases.
- [ ] 4. One helper answers the question. A case with a real ended child that nobody collected is red without it.
- [ ] 5. The time of the affected jobs is given before and after.

## Constraints
- Files: `plugins/sdlc/scripts/dispatch.py`, `plugins/sdlc/scripts/solo_run.py`, `plugins/sdlc/scripts/supervisor.py`, `plugins/sdlc/scripts/fleet_status.py`, `plugins/sdlc/scripts/wtroot.py`, `plugins/sdlc/scripts/report.py`, `plugins/sdlc/scripts/fanout.py`, `plugins/sdlc/scripts/traces/detectors/escalation.py`
- Shared: `changelog.d/**`, `docs/references/sdlc-internals.md`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1604: Read in full. Tried on macOS with real processes: ended but still listed, gone, running, stopped, and one of another user. All five are right. Commit 5034d831a04ffcc6c53e8bc397c38489b39f2612 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
