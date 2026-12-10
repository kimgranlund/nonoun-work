---
id: T-0963
title: "fanout.py handoff pathspec matches only direct task folders"
type: bug             # feature | bug | chore | spike | idea
status: claimed        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0963-t0963
worktree: ../nonoun-work.worktrees/T-0963-t0963
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`fanout.py` picks up only `<trel>/<task>/handoff.md`, not handoff files in nested folders.

## Intent
- Do:
- First confirm each item still holds on current main (it was found by the T-0957 triage on 2026-12-10). Drop an item that no longer holds and name the command that showed it; if none holds, report `already-fixed`.
  1. `plugins/sdlc/scripts/fanout.py:1807` uses the pathspec `{trel}/*/handoff.md`, which git also matches in nested folders. Restrict it to direct children (for example `:(glob){trel}/*/handoff.md`), with a selftest case that has a nested `handoff.md` and a negative control.
- Non-goals: no other fanout change; no changelog.
- Done when: the criteria pass.

## Context
- Found by the T-0957 NOTES.md triage; the item text is in `docs/work/NOTES.md` under its source ticket heading. `plugins/sdlc/AGENTS.md` holds the sdlc rules and checks.
- Related closed tickets: none found by search. Read their Outcome before changing the code they touched.

## Acceptance criteria
- `python3 plugins/sdlc/scripts/fanout.py selftest` passes, and the new case fails on the unchanged pathspec (show the run).
- `bash plugins/sdlc/scripts/check.sh --changed` passes; `git diff --check` is clean.

## Constraints
- The failing test lands with the fix. No em dashes.
