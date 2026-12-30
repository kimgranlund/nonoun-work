---
id: T-1420
issue: 811
title: "sdlc: find out why two tickets cost a third of a release"
type: spike           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-28
---

## Goal
We know what made the most expensive tickets expensive.

## Intent
- Do: read the run records of T-1136 and T-1114 and of the three most expensive tickets since, and name what they share.
- Non-goals: a budget rule.
- Done when: the criteria below hold.

## Context
The maintainer chose "Ticket it" for learning 7 on the What shipped page on 2026-12-28. T-1136 cost $28.44 and T-1114 $15.76 in 1.0.59, estimated. In 1.0.93 T-1374 cost $53.20 and T-1378 $44.12, and in 1.0.94 T-1371 cost $47.51.

## Acceptance criteria
- [ ] 1. A table per ticket: size, criteria, number of checks, and cost of building and of checking.
- [ ] 2. What they share, with a number for each statement, and what was not found.
- [ ] 3. At most three proposals, each with what it would have saved.

## Constraints
- Files: `docs/reports/`
- Shared: `docs/README.md`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (docs/reports/2026-12-30-expensive-tickets.md: table for six tickets, repeated cache writes after waits are 55 percent of building cost, three proposals) · verifier: none · base: none
- Changed: see commits
- Commits: none
