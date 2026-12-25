---
id: T-1331
issue: 704
title: "sdlc: a landing without a ticket follows the rules it lacked by accident"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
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

## Outcome

2026-12-25 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 18e4c9a191de
- Changed: see commits
- Commits: 238d8d8 T-1331: sdlc: a landing without a ticket follows the rules it lacked by accident; 04e9504 T-1331: record lane T-1331-t1331
- Check: 1 With `write_areas: on`, the pass counts only for the commit it judged: pass
- Check: 2 A gate that ran no tests is no pass: pass
- Check: 3 A red gate names its log and the way on; a waiting gate is not called red: pass
- Check: 4 A conflict in a `merge_union:` file merges by union: pass
- Check: 5 `--backup` on a finished lane pushes only for a lane that landed into the main checkout's branch: pass
- Check: 6 A rerun after a stop between the landing and `lane_after_land:` says the commands did not run: pass
- Check: 7 The table says what holds now, and each new rule has a case that fails without it: pass
- Deviation: loosened check approved: Kim Granlund: "Approve it (Recommended)", 2026-12-25: finish --no-ticket merges a conflict in a merge_union: file by union, behind merge_union_gate:, as a landing with a ticket does: plugins/sdlc/scripts/lane_landing.py: `finish --no-ticket` no longer stops on a conflict in a `merge_union:` file; it merges by union, behind `merge_union_gate:` when set, as `finish` with a ticket does (criterion 4).
- Follow-up: note: plugins/sdlc/scripts/lane_landing.py resolve_conflicts: the order... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/lane_landing.py judged_commit: by reading, no... -> notes.md
- Follow-up: note: neighbor cases run here and green: finish, one_list, one_run... -> notes.md
- Follow-up: note: own_checks, loosened_checks, by_hand_checks and landing did not... -> notes.md
- Follow-up: note: the gate of finish --no-ticket now runs through fanout.gate_argv... -> notes.md
