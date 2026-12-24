---
id: T-1305
issue: 678
title: "sdlc: the working code of lanes.py lives in one module per area"
type: chore           # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1304]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-23
claimed_by: nonoun-author 2026-12-24
branch: lane/T-1305-t1305
worktree: ../nonoun-work.wt/T-1305-t1305
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Two tickets that change different areas of `lanes.py` do not meet in its working code or its usage text.

## Context
The plan and its numbers: `docs/planning/sdlc/landing-refactor.md`.

`dispatch.py`, `fanout.py`, `solo_run.py`, `tickets.py` and others import names from `lanes`. A landing runs `lanes.py` from the main checkout while it replaces that checkout's files, so a module loaded late could come from the new version.

Facts from the base, to be confirmed against the tree you start from:
- Five scripts take 37 names from `lanes`: `dispatch.py` 12 (`Ctx LaneError close_lane discover has_ref host_record pin pin_review port_of read_json ready_state snapshot`), `fanout.py` 21 (`Ctx LaneError NODE_MODULES RECORD add_exclude append carry_records close_lane config copy_newer copy_record discover host_record landed_and_gone open_lane read_json runtime_records samepath sweep tool_files under`), `solo_run.py` 7 (`Ctx LaneError discover family lane_states open_lane samepath`), `tickets.py` 8 (`Ctx discover landed open_lane out patch_landed resolve_into still_open`), `wtroot.py` 3 (`DISPOSABLE cwd_user in_use`).
- Replaced at run time: `pin_review` by the selftest of `dispatch.py` (two places). In `lanes_tests/`: `git`, `copy_sdlc`, `write_claims`, `flock` and `carry_lane_records` on the loaded module (14 places). A name that is only passed on from `lanes.py` would no longer reach the code that uses it.
- `lanes_tests` is imported only by `selftest`. A landing must not load it, nor load any module after it has started to replace files (criterion 7).
- `case_no_prune` in `lanes_tests/closing.py` reads `scripts/*.py`, so new `lane_*.py` files are covered by it.
- `loosened.py` does not see a planted fault that is lost from `lanes_tests/` until T-1329 has landed. So the report lists the number of rows per table before and after (186 in all).

## Acceptance criteria
- [ ] 1. The working code is in modules by the same areas as the tests (T-1304), each with the part of the usage text that describes it, plus one for shared helpers. Modules depend on each other in one direction, and a check fails on a cycle.
- [ ] 2. `lanes.py` is the command: it reads the arguments and passes on every name that another script or test takes from it today. No importing script changes, except the file name in the planted fault MOVE-PARENTS of `migrate-worktrees.sh`, whose marked line moves to `lane_opening.py`.
- [ ] 3. Every moved function and class has the same syntax tree as on the base; none is missing or there twice. Changes that a move needs are listed in the report, and nothing else changes.
- [ ] 4. `lanes.py --help` and the help of each command are the same byte for byte.
- [ ] 5. A name a test or another script replaces at run time still takes effect. The report lists each such place.
- [ ] 6. Planted faults aim at the module that holds the marked line, and none of the 186 is lost, each seen red; new ones for new cases are fine. This holds for faults that other scripts plant in `lanes.py` too.
- [ ] 7. A case replaces the script files in the main checkout during a `finish`, and the landing ends with the version it started with.
- [ ] 8. The full selftests of `lanes.py` and of the scripts that import it pass, `migrate-worktrees.sh` included.
- [ ] 9. `check_select.py` selects no fewer jobs for any script in `plugins/sdlc/scripts/` than on the base.

## Constraints
- Starts after T-1304 has landed.
- Move only. A fault you find goes under Notes.
- No GitHub writes, no CI, no paid calls, no installs.
- Files: `plugins/sdlc/scripts/lanes.py`, `plugins/sdlc/scripts/lane_*.py`, `plugins/sdlc/scripts/lanes_tests/**`, `plugins/sdlc/scripts/check_select.py`, `plugins/sdlc/scripts/migrate-worktrees.sh`
- Shared: `plugins/sdlc/scripts/check.sh` (only the `lanes` job lines), `.sdlc/config`, `changelog.d/**`, `docs/references/sdlc-internals.md`, `plugins/sdlc/AGENTS.md`
