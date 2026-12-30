---
id: T-1506
issue: 1011
title: "sdlc: a removal test of the lanes does not depend on the order of the lanes"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
claimed_by: codex 2026-12-30
---

## Goal
The removal test PIN-KIND is red for its own reason in every run, whatever the order of the lanes.

## Intent
- Do: the case `case_pin_review` in `lanes_tests/ready.py` and other removal tests that take the first of several lanes.
- Non-goals: a change of how `lanes.py` chooses a lane, a faster test (T-1501).
- Done when: the criteria below hold.

## Context
Codex saw it while profiling for T-1501: PIN-KIND replaces the search for the first lane that is no integration tree by `mine[0]`. When the working lane comes first in the list, the replaced code gives the same answer, and the fault passes. In the full release check of 1.0.98 the test was red as it should be, so the order differs between runs or machines.

## Acceptance criteria
- [ ] 1. The case fixes the order, or tries both orders. PIN-KIND is red in both.
- [ ] 2. The report says what decides the order today, with the line in `lanes.py`.
- [ ] 3. The other removal tests in `lanes_tests/ready.py` that depend on an order are named, and repaired in the same way, or the report says that there are none and how that was looked for.
- [ ] 4. Run ten times in a row, the case gives the same result each time.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/lanes_tests/ready.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (Built in #1014 at 2a161bcca, in main with 32be5599f. The case ran ten times in a row green on macOS. The control with the opposite order was red. The joined checks passed: 168 jobs, design gate 52 checks.) · verifier: none · base: none
- Changed: see commits
- Commits: none
