---
id: T-1419
issue: 810
title: "design: try the browser test of T-1162 under real load"
type: spike           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-28
---

## Goal
We know whether the browser test still fails on a busy computer.

## Intent
- Do: run it many times at a load above the number of cores, and close the matter either way.
- Non-goals: a rewrite of the test without a failure.
- Done when: the criteria below hold.

## Context
The maintainer chose "Ticket it" for learning 8 on the What shipped page on 2026-12-28. The failure behind T-1162 (#362) was never repeated, because the load was 7 to 9. On 2026-12-28 the computer reached a load of 38 with 20 cores while release checks ran.

## Acceptance criteria
- [ ] 1. At least 30 runs at a load above twice the number of cores, with the load and the number of cores written beside each.
- [ ] 2. If it fails: the output, the cause and a ticket. If it never fails: the learning is closed with the numbers.

## Constraints
- Files: `plugins/design/skills/`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Codex ran the test 30 times at a load above twice its five processors, with load and time beside each run on issue 810: 29 of 30 failed. The cause is a start window that a busy computer uses up before the first check starts. T-1440 (#878) repairs it. Learning 8 is closed with these numbers.) · verifier: none · base: none
- Changed: see commits
- Commits: none
