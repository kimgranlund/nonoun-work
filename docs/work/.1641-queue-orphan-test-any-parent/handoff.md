---
id: T-1641
issue: 1287
title: "sdlc: the queue test for orphans passes wherever the system hands them over"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
The test of the queue gives one answer on every Linux machine, in a container too.

## Intent
- Do: Let the test accept the parent that the system really gives an orphan, or bring its own, without weakening what it proves.
- Non-goals: A change to how the queue finds or ends left-over processes, unless the test shows a real fault there.
- Done when: the criteria below hold.

## Context
You found this during #1282: the test expects the parent to be process 1, but `check_pool.py` adopts orphans on Linux, so the child gets another parent. Start after #1285 is on main. If the queue itself misses such an orphan, that is the more important fault: say so first.

## Acceptance criteria
- [ ] 1. The case passes under a process that adopts orphans and under process 1. Both are shown.
- [ ] 2. The pull request answers with a try whether the queue itself finds an orphan that was adopted.
- [ ] 3. A planted left-over process that is not found keeps the case red in both settings.
- [ ] 4. The other cases stay as they are, by name and number.

## Constraints
- Files: `plugins/sdlc/scripts/gate_lock.py`
- Shared: `changelog.d/**`

## Outcome

2027-01-01 · lane: full L1 · verdict: closed by reason (T-1641: The long check is green on a Mac with all 78 selected jobs, and the queue test still finds a leftover process wherever the system hands it over. Commit 2174c0b293269a22eabba28b8d44f468057abac0 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
