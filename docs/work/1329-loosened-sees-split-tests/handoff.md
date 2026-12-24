---
id: T-1329
issue: 702
title: "sdlc: the detector for loosened checks sees tests and planted faults that live in a folder of their own"
type: bug             # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-24
claimed_by: nonoun-author 2026-12-24
branch: lane/T-1329-t1329
worktree: ../nonoun-work.wt/T-1329-t1329
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
When a lane removes a test case or a planted fault from `lanes_tests/`, `loosened.py signs` says so, as it did while they stood in `lanes.py`.

## Context
T-1304 moved the tests of `lanes.py` into `plugins/sdlc/scripts/lanes_tests/`. The check of that ticket dropped one row from each of the nine fault tables: on the old file each gave a sign `a`, in the new files none does. The maintainer approved the move on 2026-12-24 with this repair.

Two causes seen so far, to be confirmed: a folder named `<script>_tests` does not match `TEST_NAME`, so its files have no cases; and a table that another file joins and runs (`lanes_tests/__init__.py`, `fixtures.py`) is not followed, because `Python.count` reads one file.

## Acceptance criteria
- [ ] 1. Removing one row from any fault table in `lanes_tests/*.py` gives a sign `a` that names the file. Shown for each of the nine tables on a copy, with the control that an unchanged copy gives none.
- [ ] 2. Removing one `@cases` function, one labelled check inside a case, or a whole file of `lanes_tests/` gives a sign.
- [ ] 3. Moving a table or a case from one file of the folder to another, or from the script to its folder, gives no sign when nothing is lost: the script and its test folder are counted as one. Shown with the move of T-1304 itself (its merge commit against its first parent).
- [ ] 4. A row added in one file does not hide a row lost in another: the sign names what is lost, or the report states this limit in the docstring with an example.
- [ ] 5. `loosened.py replay` over the last 120 merges gives the same signs as before, and each difference is explained in the report.
- [ ] 6. Each new rule has a selftest case that fails without it, and the full `loosened.py selftest` passes.

## Constraints
- No GitHub writes, no CI, no paid calls, no installs.
- Files: `plugins/sdlc/scripts/loosened.py`
- Shared: `changelog.d/**`, `docs/references/sdlc-internals.md`
