---
id: T-0987
title: "check.sh --changed with no base uses SDLC_BASE_SHA when it is set"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0987-t0987
worktree: ../nonoun-work.worktrees/T-0987-t0987
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`check.sh --changed` with no base argument diffs against `$SDLC_BASE_SHA` when it is set, so a committed lane is never checked against itself.

## Intent
- Do:
  - First confirm on current main: in a lane whose work is committed, `SDLC_BASE_SHA=<base> bash plugins/sdlc/scripts/check.sh --changed` prints `nothing to check (base HEAD)` and exits 0.
  - In `plugins/sdlc/scripts/check.sh:31`, default `changed` to `$SDLC_BASE_SHA` when it is set and no base is given; keep `HEAD` otherwise. Update the usage comment at lines 11 and 14.
  - Add a regression case to the check.sh selftest or its owning test: with `SDLC_BASE_SHA` set to a commit before a committed change, `--changed` with no argument selects jobs. It must fail on the current code.
- Non-goals: no change to `check_select.py` job selection; no change when a base argument is given.
- Done when: the criteria pass.

## Context
- Happened twice on 2026-12-10 during the T-0972 to T-0984 wave: the conductor's recheck of the merged T-0972 lane, and the T-0979 verifier, each printed `nothing to check (base HEAD)` and exited 0. Role prompts say to export `SDLC_BASE_SHA`; the builder agents say `check.sh --changed $SDLC_BASE_SHA`; ticket criteria often say `check.sh --changed` with no argument.
- Plugin rules and checks: `plugins/sdlc/AGENTS.md`.

## Acceptance criteria
- The new regression case passes, and fails with the `check.sh` change reverted (show the red run).
- `bash plugins/sdlc/scripts/check.sh --changed <base sha>` exits 0; `git diff --check` is clean.

## Constraints
- The failing test lands with the fix. No em dashes. No changelog, no version bump.

## Outcome

2026-12-10 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 183748e7ac86
- Changed: see commits
- Commits: 811cc83 T-0987: check.sh --changed base from SDLC_BASE_SHA; 7ed6f41 T-0987: record lane T-0987-t0987
- Check: 1 The new regression case passes, and fails with the check.sh change reverted: pass
- Check: 2 `bash plugins/sdlc/scripts/check.sh --changed <base sha>` exits 0; `git diff --check` is clean: pass
- Follow-up: note: plugins/sdlc/scripts/check.sh:14 the usage comment line now exceeds... -> notes.md
