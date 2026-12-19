---
id: T-1113
issue: 304
title: "port-zombie-sweep: owned lifecycle for disposable servers"
type: feature        # feature | bug | chore | spike | idea
status: claimed       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1113-t1113
worktree: ../nonoun-work.worktrees/T-1113-t1113
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`port-zombie-sweep` shows how a disposable server avoids becoming an orphan: loopback on port zero, readiness, the assigned address, and an owned teardown (#295).

## Context
- Source: issue #295 (P2).
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view <n>`. Its acceptance checks state the intent; the criteria below are what this ticket must show.
- Read `plugins/dev-tools/AGENTS.md` before editing. Keep each `SKILL.md` under its size limit by moving sections to `references/`.
- Examples and fixtures are synthetic. Name no real product, person or private project.
- Target: `plugins/dev-tools/skills/port-zombie-sweep/`. The read-only sweep and its approval rule for other processes stay as they are.

## Do
- Add the prevention example: two concurrent fixtures with unique addresses and distinct response markers; success, failure, startup error and cooperative cancellation each awaiting teardown with the listener gone; subprocess ownership kept, with what a supervisor can clean after abrupt termination and a report of survivors when ownership is unclear; a separate long-running listener that neither teardown nor the sweep stops.
- If the example is runnable, put it under `scripts/` with its command.

## Acceptance criteria
- SKILL.md links the prevention example, and the example states the unrelated-listener control.
- Any added script runs from its stated command and leaves no listener behind (`lsof` or equivalent in the result).
- `python3 scripts/check-packaging.py` and `git diff --check` pass.
