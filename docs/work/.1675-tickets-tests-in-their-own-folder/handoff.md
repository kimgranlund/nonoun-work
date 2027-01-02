---
id: T-1675
issue: 1350
title: "sdlc: the tests of tickets.py stand in their own folder"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-01
---

## Goal
An agent that changes `tickets.py` reads the program without its tests.

## Intent
- Do: Move the cases out of `tickets.py` into `tickets_tests/`, in files by subject, as `steps_tests/` does for the steps.
- Non-goals: A new case, a changed case or a changed behaviour; renaming a command.
- Done when: the criteria below hold.

## Context
`tickets.py` has 11,872 lines, and about 5,420 of them are tests. #1294 and #1295 show the form and the proofs that a reviewer needs. It is the largest program here. Start after the ticket about `dispatch.py`, one move at a time.

## Acceptance criteria
- [ ] 1. `tickets.py selftest` works as before with the same options, and the list of cases is the same by name and number before and after. The pull request shows the comparison.
- [ ] 2. Each moved case is the same text, apart from the names it imports. A script in the pull request shows it.
- [ ] 3. `loosened.py signs` finds nothing.
- [ ] 4. A change to a file in the new folder selects the same jobs as a change to the program. A case in the selector shows it.
- [ ] 5. The selftest also runs from an installed copy of the plugin, outside this repository.
- [ ] 6. No part takes longer than today, measured alone on the same computer.

## Constraints
- Files: `plugins/sdlc/scripts/tickets.py`, `plugins/sdlc/scripts/tickets_tests/**`, `plugins/sdlc/scripts/shards.py`
- Shared: `changelog.d/**`, `plugins/sdlc/scripts/check.sh`, `plugins/sdlc/scripts/check_select.py`

## Outcome

2027-01-02 · lane: full L2 · verdict: closed by reason (T-1675: The change was read, and the long check of the joined batch is green on the Mac. Commit acdebed68ab043807951a340bec11442fa6b47ed is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
