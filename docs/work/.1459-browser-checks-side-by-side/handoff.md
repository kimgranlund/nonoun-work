---
id: T-1459
issue: 909
title: "design: the browser suite runs two or three checks at once"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
The browser suite of a release can run two or three checks at once with the same results.

## Intent
- Do: an option for several checks at once.
- Non-goals: removing checks; running the suite in GitHub CI; the reuse of earlier passes, which is T-1428.
- Done when: the criteria below hold.

## Context
Split from T-1428 on 2026-12-29. At 1.0.94 the 51 checks took 2,974 s, one after another. `wireframe-review` took 1,044 s of it. Begin when T-1428 is merged, because both change the same two scripts. A cloud session has no real browser for this. Build it against the stub test. nonoun-author runs the real trials on a Mac.

## Acceptance criteria
- [ ] 1. With two and with three checks at once, the stub test gives the same results and records as one after another. A failed, a stopped and an interrupted check are each named right.
- [ ] 2. A check that needs the machine for itself is named in one list and runs alone.
- [ ] 3. A stop of the suite ends every check that it started. The case leaves no process behind.
- [ ] 4. Without the option nothing changes.
- [ ] 5. By nonoun-author: three whole real runs with two and with three at once, with the times and the load.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `scripts/check-design-browser.sh`, `scripts/test-design-browser.sh`
- Shared: `changelog.d/**`, `plugins/design/AGENTS.md`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (Built in #909, in main since 1.0.98. Criterion 5 measured on 2026-12-30: three whole runs at two (1726, 1773, 1657 s) and three at three (1168, 1165, 1164 s), no failure.) · verifier: none · base: none
- Changed: see commits
- Commits: none
