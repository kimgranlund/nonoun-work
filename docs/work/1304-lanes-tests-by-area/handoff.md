---
id: T-1304
issue: 677
title: "sdlc: the lanes.py tests live in one file per area"
type: chore           # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1303]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-23
claimed_by: nonoun-author 2026-12-24
branch: lane/T-1304-t1304
worktree: ../nonoun-work.wt/T-1304-t1304
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Two tickets that change different areas of `lanes.py` do not meet in its tests.

## Context
The plan and its numbers: `docs/planning/sdlc/landing-refactor.md`.

Eleven of twelve past tickets on `lanes.py` edited the one shared test list. The planted faults are text swaps on marked lines of `lanes.py`, run from a copy; a marked line that is missing fails loudly. `case_retire_race` loads the script a second time.

Counted on 2026-12-24, after T-1303 landed: 152 `case_*` functions, 186 planted faults in 9 tables (`MUTANTS`, `MUTANTS_2`, `MUTANTS_3`, `AREA_`, `PIN_`, `LAND_`, `LOOSE_`, `CHECKS_` and `ONCE_MUTANTS`), and `run_selftest`, one function whose 23 inner functions register the cases. The tests use 28 names of the working code and no `global`. `lanes.py` runs as a command, so a test file that imports `lanes` gets a second copy of the module: `selftest` catches `LaneError` by class, and that has to be the class the cases raise. `check.sh` is a `gate_files:` entry, so a change there is first judged by main's version.

## Acceptance criteria
- [ ] 1. The cases, their fixtures and their planted faults are in a folder `plugins/sdlc/scripts/lanes_tests/`, one file per area (open, claims, ready and verdict, land, close and sweep, view), each registering its own cases. Shared fixtures have a file of their own.
- [ ] 2. The working code of `lanes.py` does not change: every function and class that is not a test has the same syntax tree as on the base, apart from the one that starts the tests.
- [ ] 3. Every moved test function has the same syntax tree as on the base; none is missing or there twice. `run_selftest` is the one function that is split: each of its inner functions keeps its tree. A table of planted faults may be split too: each row keeps its tree. Changes that a move needs, such as an import or the path of the script, are listed in the report, and nothing else changes.
- [ ] 4. `lanes.py selftest`, `--list` and `--shard i/n` work as before, with the same cases and the same number of planted faults, each seen red.
- [ ] 5. An installed plugin and a copy of the scripts folder still run it, and `check_select.py` picks the `lanes` jobs for a change in any of the new files, with a case for that.
- [ ] 6. The full selftests of `lanes.py` and of the scripts that import it pass.

## Constraints
- Starts after T-1303 has landed.
- Move only. A fault you find goes under Notes.
- No GitHub writes, no CI, no paid calls, no installs.
- Files: `plugins/sdlc/scripts/lanes.py`, `plugins/sdlc/scripts/lanes_tests/**`, `plugins/sdlc/scripts/check.sh`, `plugins/sdlc/scripts/check_select.py`, `plugins/sdlc/scripts/shards.py`
- Shared: `changelog.d/**`, `docs/references/sdlc-internals.md`, `plugins/sdlc/AGENTS.md`
