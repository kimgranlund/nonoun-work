---
id: T-0964
title: "Every run_guard and red_first caller passes a tmp dir"
type: bug             # feature | bug | chore | spike | idea
status: claimed        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0964-t0964
worktree: ../nonoun-work.worktrees/T-0964-t0964
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Every caller of `run_guard` and `red_first` passes the scratch dir the helpers expect, so no check writes scratch files into the tree.

## Intent
- Do:
- First confirm each item still holds on current main (it was found by the T-0957 triage on 2026-12-10). Drop an item that no longer holds and name the command that showed it; if none holds, report `already-fixed`.
  1. Callers without `tmp`: `steps.py:4108`, `:4620`, `:4712`, `:4873`, `:5131`, `redck.py:209`, `specgate.py:163`, `traces/rerun.py:115` (paths under `plugins/sdlc/scripts/`). Read `run_guard` and `red_first` first to confirm what a missing `tmp` does; pass the right dir at each call, or make the helper require it, whichever the code's own pattern shows.
  2. Add a selftest case or a check that fails when a call omits `tmp`, with a negative control.
- Non-goals: no behaviour change beyond where scratch files go; no changelog.
- Done when: the criteria pass.

## Context
- Found by the T-0957 NOTES.md triage; the item text is in `docs/work/NOTES.md` under its source ticket heading. `plugins/sdlc/AGENTS.md` holds the sdlc rules and checks.
- Related closed tickets: T-0726 (steps.py split passes tmp to run_guard and red_first; its follow-up noted the other callers), T-0211, T-0657. Read their Outcome before changing the code they touched.

## Acceptance criteria
- `grep -n 'run_guard(\|red_first(' plugins/sdlc/scripts -r` shows every call with a tmp argument, or the report explains each exception.
- The new case passes and fails with one `tmp` removed (show the run).
- `bash plugins/sdlc/scripts/check.sh --changed` passes; `git diff --check` is clean.

## Constraints
- No em dashes.
