---
id: T-0988
title: "steps.py amend and swap refuse an unrecorded retag base when no dispatch record exists"
type: bug             # feature | bug | chore | spike | idea
status: claimed        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0988-t0988
worktree: ../nonoun-work.worktrees/T-0988-t0988
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
steps.py amend and swap refuse an unrecorded retag base when no dispatch record exists.

## Intent
- Do:
  - First confirm on current main: `plugins/sdlc/scripts/steps.py` `red_green_at_base` (about line 4616) checks the base against `dispatched_bases` only when a builder or solo `*.dispatch.json` exists; with none (a `run.sh`-only flow), a `base:` line or `base-sha` file naming any older ancestor is still accepted.
  - Bind the base in that case to a record the builder cannot write, such as the base `run.sh` records for the attempt; with no such record either, refuse the retag and name what is missing.
  - Add a selftest case as its own case: no dispatch record, a forged `base:` line naming an older ancestor, and the retag is refused. It must fail on the current code.
- Non-goals: no change when a dispatch record exists (T-0973 covers it).
- Done when: the criteria pass.
- (gap: which record run.sh leaves that can bind the base; default: refuse when no recorded base exists)

## Context
- Left open by T-0973 (closed 2026-12-10). Its verifier noted: "plugins/sdlc/scripts/steps.py:4615 When no dispatch record exists (run.sh-only flow), a `base:` line or base-sha file is still trusted." Read T-0973's Outcome before changing the code it touched.
- Plugin rules and checks: `plugins/sdlc/AGENTS.md`.

## Acceptance criteria
- `python3 plugins/sdlc/scripts/steps.py selftest` exits 0 (the check.sh shard jobs count), and the new case fails with the fix reverted (show the red run).
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0; `git diff --check` is clean.

## Constraints
- The failing test lands with the fix. No em dashes. No changelog, no version bump.
