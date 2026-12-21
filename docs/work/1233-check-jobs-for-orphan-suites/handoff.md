---
id: T-1233
issue: 568
title: "chore: sdlc: run the packaging check and two orphan selftests in check.sh"
type: chore           # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1233-t1233
worktree: ../nonoun-work.worktrees/T-1233-t1233
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
The local release check runs every suite the release depends on.

## Context
`check.sh` has no job for `scripts/check-packaging.py`, `fleet_doctor.py selftest` or `release-fixture-selftest.py archive`. On 2026-12-20 T-1187 passed its solo, its verifier and `check.sh --changed` with `skills/ticket/SKILL.md` 74 characters over the packaging limit; only a hand run on the combined wave found it. The plugin cannot depend on a repository script in a consumer checkout, so the packaging job must run only where `scripts/check-packaging.py` exists.

## Acceptance criteria
- [ ] `check.sh --fast` lists the three jobs in this repository. Without the repository script it skips the packaging job and says so.
- [ ] A `SKILL.md` one character over the limit turns `check.sh --changed` red in a disposable worktree. It is green on the base.
- [ ] A broken `fleet_doctor.py` or release fixture turns its job red.
- [ ] `python3 plugins/sdlc/scripts/check.py` and `git diff --check` pass, and CHANGELOG Unreleased names the change.

## Constraints
Local checks only, with fixtures in temporary folders. Never contact real GitHub.
