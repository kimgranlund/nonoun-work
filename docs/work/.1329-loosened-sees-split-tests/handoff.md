---
id: T-1329
issue: 702
title: "sdlc: the detector for loosened checks sees tests and planted faults that live in a folder of their own"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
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

## Outcome

2026-12-24 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 5c3ae7d2a8c8
- Changed: see commits
- Commits: d8bd43c T-1329: loosened.py counts a script and its test folder as one; 92f4e05 T-1329: record lane T-1329-t1329
- Check: 1 Removing one row from any fault table gives a sign `a` naming the file: pass
- Check: 2 Removing one `@cases` function, one labelled check, or a whole file gives a sign: pass
- Check: 3 A move with nothing lost gives no sign: pass
- Check: 4 A row added in one file does not hide a lost row, or the limit is in the docstring with an example: pass
- Check: 5 `replay` over 120 merges gives the same signs, differences explained: pass
- Check: 6 Each new rule has a failing-without case and the full selftest passes: pass
- Deviation: loosened check approved: Kim Granlund: Approve the check (Recommended), 2026-12-24: a script and its test folder count as one, so a test added in one file can hide one lost in another: plugins/sdlc/scripts/loosened.py: a test case lost in one file of a script and its test folder no longer signs when another file of that group gains as many or more, as criteria 3 and 4 ask.
- Follow-up: decide: lanes.py tables FIELDS and AGENTS are looped over by the tests... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/lanes_tests/closing.py:1425 needk... -> notes.md
- Follow-up: fix-now: plugins/sdlc/references/worktrees.md:149 still describes sign a as... -> notes.md
- Follow-up: note: contract dependents traced with git grep... -> notes.md
