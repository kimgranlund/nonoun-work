---
id: T-1616
issue: 1233
title: "repository: what a release check repeats although nothing changed"
type: spike           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
The maintainer can decide with numbers whether a repeat after a small repair may be shorter.

## Intent
- Do: Write a report on what `scripts/release-check-local.py` runs again when it resumes, and what of that could safely reuse a result.
- Non-goals: A change to any check; a change to when a check runs; a decision.
- Done when: the criteria below hold.

## Context
For 1.0.100 the local check ran three times. The second and the third run reused the results of `check.sh` (9 and 1 jobs ran again) and 54 of 61 browser passes. The design part still ran all 54 checks each time, 390 and 442 seconds, although only versions, logs and one setting had changed. A browser pass may be reused if its inputs did not change, and every fifth release runs all of them fresh (T-1428).

## Acceptance criteria
- [ ] 1. A table lists each of the 54 design checks with its time, the files it reads, and whether those files are known to the script or only by reading the check.
- [ ] 2. It says for each step of the release check what it repeats, what would show that a result is still valid, and what could make a reused result wrong.
- [ ] 3. Two planted cases show such a wrong reuse: an input that no list names, and a tool whose version changed.
- [ ] 4. The report recommends one course with the time it saves, and names what a person has to approve because a check would run less often.
- [ ] 5. Nothing but the report changes.

## Constraints
- Files: `docs/reports/**`
- Shared: none

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1616: Read in full. I repeated the calculation from its table. The queue for the design checks (#1240) comes first; the reuse of a result is not decided. Commit 316f5410c1f793ff056087327b8975628885afcb is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
