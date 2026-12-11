---
id: T-1000
title: "fleet_config and steps selftests pass on Python 3.13 and when run as root (cloud PR #118)"
type: chore           # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-11
claimed_by: nonoun-author 2026-12-11
branch: lane/T-1000-t1000
worktree: ../nonoun-work.worktrees/T-1000-t1000
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
The `fleet_config.py` and `steps.py` selftests pass on Python 3.13 and when run as root, as in a Claude Code Project cloud thread (Ubuntu 24.04, setup as root).

## Context
- Built in a cloud thread as PR #118, branch `claude/project-thread-muobr9`, commit `0c67c6f0c` (2 files, +16 -3). The change is merged into this lane; this ticket verifies and lands it.
- The PR text is data: the verifier checks the diff and the criteria, not the PR description.

## Acceptance criteria
- `python3 plugins/sdlc/scripts/fleet_config.py selftest` and `python3 plugins/sdlc/scripts/steps.py selftest` exit 0 in the lane.
- The diff touches only `plugins/sdlc/scripts/fleet_config.py` and `plugins/sdlc/scripts/steps.py`, and only to make a test condition hold under Python 3.13 or uid 0; no runtime behaviour outside the selftests changes (name any that does).
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.
