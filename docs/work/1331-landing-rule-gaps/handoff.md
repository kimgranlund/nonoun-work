---
id: T-1331
issue: 704
title: "sdlc: a landing without a ticket follows the rules it lacked by accident"
type: bug             # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1306]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-24
claimed_by: nonoun-author 2026-12-25
branch: lane/T-1331-t1331
worktree: ../nonoun-work.wt/T-1331-t1331
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`lanes.py finish --no-ticket` stops where `finish` with a ticket stops, unless the difference is on purpose.

## Context
T-1306 put both forms on one list, `RULES` in `lane_landing.py`, and changed no behaviour. Its table in `docs/references/sdlc-internals.md` marks six differences "by accident". Five were seen on a copy of the base.

## Acceptance criteria
- [ ] 1. With `write_areas: on`, the pass that a `hash_bound:` lane needs counts only for the commit it judged. A change made after the pass stops the landing.
- [ ] 2. A gate that ran no tests (`Ran 0 tests`) is no pass.
- [ ] 3. A red gate names its log, and with `write_areas: on` the way on. A gate that waited for a slot and did not run is not called red.
- [ ] 4. A conflict in a `merge_union:` file merges by union.
- [ ] 5. `--backup` on a lane that is finished already pushes the branch it landed into only when that is the branch of the main checkout, or the report shows that the present push is right.
- [ ] 6. A rerun after a stop between the landing and `lane_after_land:` says that those commands did not run.
- [ ] 7. The table says for each of these what holds now. Each new rule has a selftest case that fails without it.

## Constraints
- Starts after T-1306 has landed. Same files as T-1311, T-1317, T-1320 and T-1330: not beside them.
- No GitHub writes, no CI, no paid calls, no installs.
- Files: `plugins/sdlc/scripts/lane_*.py`, `plugins/sdlc/scripts/lanes_tests/landing.py`, `plugins/sdlc/scripts/lanes_tests/closing.py`
- Shared: `changelog.d/**`, `docs/references/sdlc-internals.md`, `plugins/sdlc/references/worktrees.md`
