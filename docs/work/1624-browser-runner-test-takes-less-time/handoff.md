---
id: T-1624
issue: 1251
title: "repository: the test of the browser check runner takes less time"
type: chore           # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
claimed_by: nonoun-author 2026-12-31
branch: lane/T-1624-t1624
worktree: .worktrees/T-1624-t1624
---

## Goal
The design gate gets shorter, because its longest check no longer takes three minutes.

## Intent
- Do: Measure where `scripts/test-design-browser.sh` spends its time, then remove waiting and repeated set-up.
- Non-goals: Fewer cases; a real browser in this test; a change to `check-design-browser.sh` that users of it would notice.
- Done when: the criteria below hold.

## Context
The report of T-1616 measured about 176 seconds for this check on macOS. It uses only stand-ins and no browser. It is the longest single check of the design gate, before `ui-colors` with about 100 seconds. #1243 changes this test in one line, so please start from a main that holds it.

## Acceptance criteria
- [ ] 1. The builder's report shows the time of each group of cases before and after, from three runs each on the same machine.
- [ ] 2. Every case that exists today still runs. The builder's report lists them, or shows the printed names before and after.
- [ ] 3. For each place where cases now share a set-up, one planted fault shows that a case still fails when it should.
- [ ] 4. A fixed wait is replaced only by waiting for an event, never by a shorter wait.
- [ ] 5. It runs with Bash 3.2 and with a current Bash.
- [ ] 6. If less than a quarter of the time can go, stop and report what takes it instead of changing the test.

## Constraints
- Files: `scripts/test-design-browser.sh`
- Shared: `changelog.d/**`
