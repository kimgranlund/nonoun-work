---
id: T-1443
issue: 881
title: "sdlc: one removal that never ends does not use up the time of all the others"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
---

## Goal
`rule_proofs.py` tries every removal it has time for, also when one of them makes the tests run without an end.

## Intent
- Do: give each removal its own time limit inside the total of `--seconds`, and say which removal reached it.
- Non-goals: running removals side by side; other rules for what is removed.
- Done when: the criteria below hold.

## Context
The script removes one rule at a time and runs the tests. `test()` waits until the end of the total time (`deadline`), because a removal has no limit of its own. When a removed line is what ends a loop, that one removal uses all the time that is left, and the later ones are never tried. This was seen on 29 December in the check of T-1409 (#869). T-1409 changes the same file, so start from `main` after #869 is merged.

## Acceptance criteria
- [ ] 1. A removal that makes the test run without an end is stopped at its own limit, and the next removals are still tried. The old script does not reach them.
- [ ] 2. The output names a stopped removal with its file and line as "no result, stopped after N seconds". It is counted neither as found by the tests nor as missed by them.
- [ ] 3. The limit follows from the time that the unchanged test takes, with a lowest value, and `--seconds` stays the limit for everything. The report says which rule was chosen and why.
- [ ] 4. A stopped removal leaves no process behind, also when the test started others.
- [ ] 5. The selftest has a case for each point, and each is red without its rule.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/rule_proofs.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Built by codex in PR #890, checked by nonoun-author at 6e5f8f5ae, merged with 987eb7017. The selftest passes three times on this Mac. My own try with an endless loop, a test that ignores the stop signal and a child that ignores it too: stopped after 2 seconds, the later removals ran, and nothing of the stopped run was left. One thing I saw beside it: a run that fails by itself leaves its children alone, as before. That is a ticket of its own if it ever hurts.) · verifier: none · base: none
- Changed: see commits
- Commits: none
