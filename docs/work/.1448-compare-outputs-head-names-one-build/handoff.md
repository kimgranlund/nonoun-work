---
id: T-1448
issue: 894
title: "dev-tools: compare_outputs says what each list from before holds"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
`compare_outputs.py` says what each list from before the move holds, not only the first one.

## Intent
- Do: change the first lines of the report.
- Non-goals: a change to what is compared, stored or accepted.
- Done when: the criteria below hold.

## Context
`plugins/dev-tools/skills/repo-organization/scripts/compare_outputs.py compare` can use several stored lists from before a move, to see which files change from build to build. Its `BEFORE` line gives the number of lists but the state and the file counts of the first one only. When a later build made more or fewer files, the reader sees a count that does not fit the rows below it.

## Acceptance criteria
- [ ] 1. With one list from before, the output is unchanged, byte for byte.
- [ ] 2. With several lists that hold the same number of files, one line says so with their number.
- [ ] 3. With several lists that differ in state or in file counts, the report names each list with its state and its counts. The same holds for the lists from after the move that are compared.
- [ ] 4. Each case is in the skill's test and goes red when the change is taken out.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/dev-tools/skills/repo-organization/scripts/compare_outputs.py`, `plugins/dev-tools/skills/repo-organization/scripts/test_compare_outputs.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Built by codex in PR #899, checked by nonoun-author at 5535b6811, merged with 8f6bb7cf8. Read in full, 49 tests pass here.) · verifier: none · base: none
- Changed: see commits
- Commits: none
