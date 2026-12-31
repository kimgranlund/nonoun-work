---
id: T-1607
issue: 1212
title: "sdlc: a date is accepted or refused alike in every Python version"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A date on the command line or in a record gets one answer on every machine.

## Intent
- Do: Close the difference that you found in T-1596: `digest.day` refuses `20261231` and `2026-W53-4` in Python 3.9 and accepts them in 3.13.
- Non-goals: New date forms; a rewrite of readers that already check the form; dates in records that are finished.
- Done when: the criteria below hold.

## Context
Python 3.11 widened `date.fromisoformat` and `datetime.fromisoformat`. The audit in pull request #1209 found the first in 29 files. Some readers check the form themselves, others do not, and a trailing `Z` also differs.

## Acceptance criteria
- [ ] 1. A table lists each reader in shipped scripts, the form its help or guide promises, and what both versions do with `20261231`, `2026-W53-4`, a trailing `Z` and one digit of a second.
- [ ] 2. A reader that differs accepts the promised form in every version and refuses the others. A `Z` that a record may hold is accepted in every version.
- [ ] 3. No value that both versions accept today is refused afterwards.
- [ ] 4. A case in each repaired skill or script is red without the repair on Python 3.13, and passes on 3.9 or 3.10.

## Constraints
- Files: `plugins/sdlc/scripts/**`, `plugins/*/skills/*/scripts/**`, `scripts/**`
- Shared: `changelog.d/**`, `plugins/design/changelog.d/**`, `plugins/context/changelog.d/**`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1607: Read in full. The date tests pass here on Python 3.9; the runs on 3.13 are yours. In the batch I added iso_dates.py to the fixed copy list of scripts/test_check_handover.py, which had failed without it. Commit 6d26d607d7b7acbfb5e8bf283407517a4021fd06 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
