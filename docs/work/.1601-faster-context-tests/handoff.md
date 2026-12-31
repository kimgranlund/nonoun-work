---
id: T-1601
issue: 1202
title: "context: the tests of three skills take less time"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
The full check spends less time on three jobs without a case less.

## Intent
- Do: Shorten the tests of `decision-questions`, `cross-repo-review` and `context-system`.
- Non-goals: A change to what the scripts do; fewer cases; a shared helper that makes one skill need another.
- Done when: the criteria below hold.

## Context
In the release check of 31 December these jobs took 138, 103 and 92 seconds on a machine that was full. No one has measured where their time goes. Each skill also works when it is installed alone. The limit from #824 holds: below 20 percent, stop and report.

## Acceptance criteria
- [ ] 1. Measure first: CPU seconds (child user plus system) of each job, one pair on one host, before and after. Stop when the whole saves less than 20 percent, and say so on the ticket, as with the others.
- [ ] 2. The names of the cases stay the same, and every planted fault is still caught by the case that is meant for it.
- [ ] 3. No case that starts a real process, clock or port for its own sake is replaced by a call inside the test.
- [ ] 4. A change serves the tests only. The commands behave as before.

## Constraints
- Files: `plugins/context/skills/decision-questions/**`, `plugins/context/skills/cross-repo-review/**`, `plugins/context/skills/context-system/**`
- Shared: `changelog.d/**`, `plugins/context/changelog.d/**`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1601: Read in full. All context checks passed in the long check. Commit d95ba8cf06b96af11ae8f6ee5ce2546c284c4ab6 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
