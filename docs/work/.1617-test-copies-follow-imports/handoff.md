---
id: T-1617
issue: 1234
title: "repository: a test that copies a script also copies what the script imports"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A new helper file does not break a test that knows nothing about it.

## Intent
- Do: Let the tests that copy single scripts into a temporary folder find the needed files from the imports, in one shared helper.
- Non-goals: A copy of the whole scripts folder in every test; a change to what a test checks; browser tests.
- Done when: the criteria below hold.

## Context
Some tests build a small repository and copy a few scripts into it from a fixed list. In #1221 `docs_check.py` got the helper `iso_dates.py`. `scripts/test_check_handover.py` copies `docs_check`, `onboard` and `roots` only, so three of its cases failed, after 115 seconds and only in the long check. #1228 had to add `wtroot.py` to such a list in `supervisor.py` as well. The maintainer adds the one missing name in the batch. This ticket removes the cause.

## Acceptance criteria
- [ ] 1. A list in the pull request names each test that copies single scripts from a fixed list, with file and line.
- [ ] 2. One helper finds the local modules a script imports, also through other modules and inside functions, and copies them. It reads the source and does not run it.
- [ ] 3. The tests in the list use it, or the pull request says why one does not.
- [ ] 4. A planted new import in a copied script leaves the tests green. The same plant without the helper turns them red.
- [ ] 5. A script that a test leaves out on purpose stays out, and the test names it.
- [ ] 6. The time of the changed tests is measured before and after.

## Constraints
- Files: `scripts/test_*.py`, `plugins/sdlc/scripts/supervisor.py`, `plugins/sdlc/scripts/settings_check.py`, `plugins/sdlc/scripts/check.py`, `plugins/sdlc/scripts/module_copy.py`
- Shared: `changelog.d/**`, `docs/references/sdlc-internals.md`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1617: Read in full. The helper copies every file the old lists named, `wtroot.py` included, and the long check of the joined batch is green. Commit b4838129ecc09ab75b0bde71a55ee6df80e700d4 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
