---
id: T-1015
issue: 131
title: "lanes.py open moves an untracked main skips.md into the lane"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-14
claimed_by: nonoun-author 2026-12-14
branch: lane/T-1015-t1015
worktree: ../nonoun-work.worktrees/T-1015-t1015
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
Opening a lane leaves no untracked `skips.md` behind in the main checkout: `lanes.py open` moves an untracked `<task dir>/skips.md` from the main checkout into the lane it opens, so finish and close leave main clean.

## Context
- Fleet retro 2026-12-14, row 4 (`docs/reports/2026-12-14-fleet-retro.md`, 7 of 10, verifier `.sdlc/runtime/tasks/fleet-retro-2026-12-14/verify/verifier-L1.md`).
- Repro: the factory runs `steps.py lane docs/work/<folder>` in the main checkout before the lane exists (the repo guidance says pick the lane first). With no lane yet, `steps.py lane` writes `docs/work/<folder>/skips.md` in main (`plugins/sdlc/scripts/steps.py:288`; once a lane owns the task it writes the lane twin instead, T-0787). `lanes.py open` then creates the lane, and `solo_run.py` writes the lane's own `skips.md`. At finish, close renames the tracked folder to `docs/work/.<folder>/` and the untracked main copy stays in `docs/work/<folder>/skips.md`.
- Seen on T-1013 and T-1014 (2026-12-14): both needed a manual `rm`.
- Expected: after `lanes.py open`, the main checkout holds no untracked `skips.md` for that ticket; its lines are in the lane's `skips.md` (merged, not duplicated, when the lane already has one).
- outcome metric: the new `lanes.py` selftest case, before: red.

## Acceptance criteria
- (red) A `lanes.py` selftest case runs `steps.py lane` on a ticket folder in a fixture main checkout, then `lanes.py open --claim`, and asserts `git status --porcelain` in main lists no `skips.md` and the lane's `skips.md` holds the `- lane:` line; a copy with the move removed fails it.
- `python3 plugins/sdlc/scripts/lanes.py selftest` and `python3 plugins/sdlc/scripts/steps.py selftest` exit 0.
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.

## Outcome

2026-12-14 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 08b2739a86d0
- Changed: see commits
- Commits: 22e131a T-1015: lanes.py open moves an untracked main skips.md into the lane; 314d7b0 T-1015: record lane T-1015-t1015
- Check: 1 (red) lanes.py selftest case: steps.py lane in fixture main, then lanes.py open, asserts no skips...: pass
- Check: 2 lanes.py selftest and steps.py selftest exit 0: pass
- Check: 3 check.sh --changed $SDLC_BASE_SHA exits 0: pass
- Follow-up: note: plugins/sdlc/scripts/lanes.py case_open_skips opens with --ticket... -> notes.md
