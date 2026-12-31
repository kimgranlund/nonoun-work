---
id: T-1618
issue: 1240
title: "repository: on a Mac the design checks start as soon as a slot is free"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
The design part of every local release check takes about half as long, and every check still runs.

## Intent
- Do: Replace the groups of four in `scripts/check-design.sh` with a queue that also works in Bash 3.2.
- Non-goals: A check that is left out or reused; more than four checks at once; a new minimum for Bash; the order in the report.
- Done when: the criteria below hold.

## Context
`check-design.sh` uses `wait -n`, which needs Bash 4.3. The Bash of macOS is 3.2, so there it waits for a whole group of four before it starts the next one. In the three local runs of 1.0.100 the gate took 403, 390 and 442 seconds. From the times in the report of T-1616, a queue with four slots would take about 223, 212 and 225 seconds, and about 180 if the longest checks start first. This is a calculation, not a measurement: the checks share the processor. It helps every run and lets no check go, so it comes before the reuse of a result that the report proposes.

## Acceptance criteria
- [ ] 1. With Bash 3.2 a new check starts as soon as one of the four slots is free. A case with short stand-ins shows it, and is red with the old grouping.
- [ ] 2. Each check runs exactly once, with the same command, folder and environment as before. The list of names before and after is the same.
- [ ] 3. A red check, a check that is ended by a signal and a missing command are still red, and the report prints them in the same order as today.
- [ ] 4. An interrupted gate leaves no check running.
- [ ] 5. The longest checks start first, from a list in the script or from the last times. A missing time does not leave a check out.
- [ ] 6. Tried with Bash 3.2 or, where there is none, the maintainer tries it on a Mac before it lands. The pull request says which.

## Constraints
- Files: `scripts/check-design.sh`, `scripts/test-design-browser.sh`, `scripts/test-check-design*.sh`
- Shared: `changelog.d/**`, `docs/references/**`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1618: Tried with Bash 3.2 on a Mac: the queue works and an interrupt leaves nothing running. The design gate took 191 s, where it took 401 s earlier today. One test now also accepts how Bash 3.2 reports a missing command. Commit 131235ae880035aa3072bf4b368d5400dd356e9e is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
