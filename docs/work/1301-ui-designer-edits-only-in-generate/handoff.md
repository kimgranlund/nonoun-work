---
id: T-1301
issue: 674
title: "sdlc: ui-designer edits project files only in generate mode"
type: feature        # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1300]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-23
claimed_by: nonoun-author 2026-12-24
branch: lane/T-1301-t1301
worktree: ../nonoun-work.wt/T-1301-t1301
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A `ui-designer` run whose handoff says `plan` or `review` cannot change project files with the edit tools.

## Context
The handoff's mode line picks plan, review or generate, and only generate edits. That rule is an instruction today. The maintainer declined a block on 2026-10-14 until a mis-edit was seen, and asked for it on 2026-12-23. `plugins/sdlc/hooks/block-role-write.sh` already holds the same limit for the read-only roles.

## Acceptance criteria
- [ ] 1. In plan and review mode, Edit and NotebookEdit are refused, and Write is refused outside the run's report path and scratch files. The message names the mode.
- [ ] 2. In generate mode nothing changes.
- [ ] 3. The mode comes from the run's own dispatch and handoff, not from the agent's words. When it cannot be read, the edit is refused and the message says why.
- [ ] 4. Every other role, and a session with no role, is treated as before.
- [ ] 5. Hook selftest cases cover plan, review, generate, an unreadable mode and one other role. Each fails when its rule is removed.
- [ ] 6. The comment in `_role.sh` that says no hook holds this rule, and the 2026-10-14 line in `docs/work/DECISIONS.md`, are brought up to date.

## Constraints
- Starts after T-1300 has landed.
- Out of scope: shell commands (T-1300 records those) and Codex runs.
- No GitHub writes, no CI, no paid calls, no installs.
- Files: `plugins/sdlc/hooks/block-role-write.sh`, `plugins/sdlc/hooks/_role.sh`, `plugins/sdlc/scripts/hook-selftest.sh`, `plugins/sdlc/scripts/dispatch.py`, `plugins/sdlc/agents/ui-designer.md`, `plugins/sdlc/agents/ui-designer-L1.md`, `docs/work/DECISIONS.md`
- Shared: `changelog.d/**`, `docs/references/sdlc-internals.md`
