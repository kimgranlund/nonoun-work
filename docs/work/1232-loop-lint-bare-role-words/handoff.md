---
id: T-1232
issue: 567
title: "bug: sdlc: the loop lint flags a prompt for naming a role"
type: bug             # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1232-t1232
worktree: ../nonoun-work.worktrees/T-1232-t1232
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`plan_check.py loop` flags polling of runs, not prompts that only mention a role or a lane.

## Context
T-1188 (#503) replaced the status-word match with `STATUS_LOOP_RE` (`plan_check.py` 246), a list of bare nouns such as `builder`, `planner`, `role` and `landing`. The build noted that a prompt which only names one of them, with nothing polled, is flagged too.

## Acceptance criteria
- [ ] Prompts that poll lanes, roles or driver actions on a fixed interval still fail: keep every #503 case.
- [ ] Prompts such as `Review the landing page copy` and `Summarize new builder job listings` at 1h pass. They fail on the base.
- [ ] `python3 plugins/sdlc/scripts/check.py` and `git diff --check` pass, and CHANGELOG Unreleased names the change.

## Constraints
Local checks only, with fixtures in temporary folders. Never contact real GitHub.
