---
id: T-1650
issue: 1296
title: "sdlc: the tests of messages.py stand in their own folder"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
An agent that changes `messages.py` reads the program without its tests.

## Intent
- Do: Move the cases out of `messages.py` into `messages_tests/`, in files by subject, as `lanes_tests/` does for the lanes.
- Non-goals: A new case, a changed case or a changed behaviour; renaming a command.
- Done when: the criteria below hold.

## Context
`messages.py` has 4,723 lines and about 1,958 of them are tests. Agents read the whole file, and each change is checked against all of it. `lanes_tests/` shows the form, with `shards.py` for the parts. Start after #1259 and #1283 are on main, because both change how the jobs are listed.

## Acceptance criteria
- [ ] 1. `messages.py selftest` works as before with the same options, and the list of cases is the same by name and number before and after. The pull request shows the comparison.
- [ ] 2. Each moved case is the same text, apart from the names it imports. `git diff --color-moved` or a script in the pull request shows it.
- [ ] 3. `loosened.py signs` finds nothing.
- [ ] 4. A change to a file in the new folder selects the same jobs as a change to the program. A case in the selector shows it.
- [ ] 5. The selftest also runs from an installed copy of the plugin, outside this repository.
- [ ] 6. No part takes longer than today, measured alone on the same computer.

## Constraints
- Files: `plugins/sdlc/scripts/messages.py`, `plugins/sdlc/scripts/messages_tests/**`, `plugins/sdlc/scripts/shards.py`
- Shared: `changelog.d/**`, `plugins/sdlc/scripts/check.sh`, `plugins/sdlc/scripts/check_select.py`

## Outcome

2027-01-01 · lane: full L2 · verdict: closed by reason (T-1650: The message tests moved to their own folder; the test selection keeps the importers of messages.py, and the jobs are green on the Mac. Commit 824c8aede87ed4268dae011e39d04b889ec64e1d is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
