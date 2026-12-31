---
id: T-1605
issue: 1208
title: "repository: tests that fail only on a slow or full machine are found"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A red check means a fault and not a slow machine.

## Intent
- Do: Find the tests that pass or fail by how fast the machine is, and repair the worst of them.
- Non-goals: A longer wait everywhere; a repeat of a failed test; a test that measures speed on purpose; browser tests.
- Done when: the criteria below hold.

## Context
A release waits for one check on GitHub and one on a full Mac. A test that depends on speed costs a whole new run of up to an hour. Such faults were repaired one at a time so far, after they had struck.

## Acceptance criteria
- [ ] 1. A list names each test in the fast check with a fixed wait, a time limit below ten seconds, or an order of two processes that nothing enforces, with the file and the line.
- [ ] 2. Each was tried under load: at least two copies of its job beside a busy processor, five times. The report gives the count of failures.
- [ ] 3. A test that failed is repaired by waiting for the event itself. The fault it was made for is still caught, shown with a planted one.
- [ ] 4. A test that never failed is left alone.
- [ ] 5. The report names the tests that cannot be tried in the cloud, and why.

## Constraints
- Files: `plugins/*/scripts/**`, `plugins/*/skills/*/scripts/**`, `scripts/**`
- Shared: `changelog.d/**`, `plugins/design/changelog.d/**`, `plugins/context/changelog.d/**`, `plugins/code-projects/changelog.d/**`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1605: Read in full and checked on a Mac together with #1257. Every job of the long check passed. The second stop signal is its own ticket, T-1628. Commit cade06aa91659f7c64f8c70ef69d83af139ea5e2 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
