---
id: T-1301
issue: 674
title: "sdlc: ui-designer edits project files only in generate mode"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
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

## Outcome

2026-12-24 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L2 (sonnet) · base: 2a7c9ddc53e2
- Changed: see commits
- Commits: 29c72f3 T-1301: ui-designer edits project files only in generate mode; f96fd14 T-1301: record lane T-1301-t1301
- Check: 1 Plan and review mode refuse Edit and NotebookEdit, and Write outside the report path and scratch ...: pass
- Check: 2 Generate mode changes nothing: pass
- Check: 3 The mode comes from the dispatch and handoff, and an unreadable mode is refused with the reason: pass
- Check: 4 Every other role and a session with no role are as before: pass
- Check: 5 Selftest cases cover plan, review, generate, unreadable mode and one other role, and each fails w...: pass
- Check: 6 The `_role.sh` comment and the 2026-10-14 line in `DECISIONS.md` are up to date: pass
- Deviation: loosened check approved: Kim Granlund: Approve the test change (Recommended), 2026-12-24: main's old hook test lets a ui-designer with no mode edit, which T-1301 stops; and Approve the check (Recommended), 2026-12-24: the read-only ui-mode command may answer from an older plugin folder: plugins/sdlc/scripts/dispatch.py:3094: the stale-install refusal (T-0808) no longer stops the new `ui-mode` command, which answers before it; a selftest case asserts this.
- Deviation: loosened check approved: Kim Granlund: Approve the test change (Recommended), 2026-12-24: main's old hook test lets a ui-designer with no mode edit, which T-1301 stops; and Approve the check (Recommended), 2026-12-24: the read-only ui-mode command may answer from an older plugin folder: gate files: plugins/sdlc/scripts/hook-selftest.sh: main's own checks refused the change
- Follow-up: note: plugins/sdlc/scripts/dispatch.py:753 a mode line with a trailing... -> notes.md
- Follow-up: note: plugins/sdlc/hooks/block-role-write.sh:30 a ui-designer started by... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/run.sh:490 the legacy run.sh path is covered... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/check_select.py per the solo report, a change... -> notes.md
