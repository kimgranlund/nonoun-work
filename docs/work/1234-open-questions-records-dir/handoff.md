---
id: T-1234
issue: 569
title: "bug: sdlc: /open-questions looks for role results in the task folder"
type: bug             # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1234-t1234
worktree: ../nonoun-work.worktrees/T-1234-t1234
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`/open-questions` finds builder, verifier and filer results in every layout.

## Context
The skill (`skills/open-questions/SKILL.md`, section 1) tells the reader to scan results `in the task dir`. Role results live in the records dir (`.sdlc/runtime/tasks/<folder>/`). T-1190 (#525) fixed the same gap in `/ask` with `task_paths.py sweep`.

## Acceptance criteria
- [ ] With a fixture under `.sdlc` and one under `work_root: docs/work`, the instructions lead to the newest builder and verifier results and to unanswered gaps.
- [ ] The skill uses `task_paths.py sweep --scope <task dir>` or `order.py records-dir` and copies no path rule.
- [ ] `python3 plugins/sdlc/scripts/check.py` and `git diff --check` pass, and CHANGELOG Unreleased names the change.

## Constraints
Local checks only, with fixtures in temporary folders. Never contact real GitHub.
