---
id: T-1629
issue: 1264
title: "sdlc: a loop that only prepares files does not count as test cases"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A landing is not stopped because a test copies fewer files, while a lost test case still stops it.

## Intent
- Do: Let `loosened.py` leave out the rows of a loop that only prepares files for a test.
- Non-goals: A change to what counts in JavaScript, Go or shell; the other signs of `loosened.py`; a new setting.
- Done when: the criteria below hold.

## Context
`cases()` counts every row of a list that a loop of the test code goes through. Measured on 31 December: a test file with two test functions, one of which copies four files in a loop, gives 5 cases. With one file in that loop it gives 2. T-1617 replaced such a list of names by a helper and went from 21 to 23 tests, and the landing still stopped for lost cases. Each such stop needs a review by hand. The counting is on purpose wide, because a table of real cases can also go through a helper with any name, such as `for row in ROWS: _run_gate(row)`. So leave out only what is surely preparation.

## Acceptance criteria
- [ ] 1. A loop whose body holds nothing but calls that copy, write, link or make files and folders, and assignments of names or paths for them, adds no case. A case each for `shutil.copy`, `write_text`, `mkdir` and `symlink_to`, with the two files from the context: both give 2.
- [ ] 2. A loop with an assert, a labelled check, a helper of the test file or any other call counts as today. A case with `_run_gate(row)` and one with a copy followed by an assert show it.
- [ ] 3. A row taken out of a table of real cases still gives the sign, also when the same loop copies a file first.
- [ ] 4. `loosened.py replay` over the last 200 merges, before and after: the pull request lists every merge whose signs differ, and says for each why the difference is right.
- [ ] 5. The rule has its own entry in the list of rules that the selftest takes out one by one, and the selftest is red without it.

## Constraints
- Files: `plugins/sdlc/scripts/loosened.py`
- Shared: `changelog.d/**`, `docs/references/sdlc-internals.md`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1629: Tried on nine risky forms: only plain file preparation stops counting as a case. The guard on main finds no loosened check in the joined change. Commit af9fed7be8eb68aa64ae622fd52a401e6bc86dd2 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
