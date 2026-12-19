---
id: T-1117
issue: 315
title: "code-projects: follow the repository's context profile"
type: feature        # feature | bug | chore | spike | idea
status: claimed       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: [T-1102]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1117-t1117
worktree: ../nonoun-work.worktrees/T-1117-t1117
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`code-projects` follows the repository's chosen context profile through setup, memory and routing checks, so a lean repository keeps its layout (#308).

## Context
- Source: issue #308 (P0). `skills/context` asks for an index in every top-level folder and root `INDEX.md` and `CONTEXT.md`, and `skills/memory` sends facts to root `CONTEXT.md` with memory off. The lean profile comes from T-1102 (#277).
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view <n>`. Its acceptance checks state the intent; the criteria below are what this ticket must show.
- Examples and fixtures are synthetic. Name no real product, person or private project. A skill in another plugin is named, never linked.
- Read `plugins/code-projects/AGENTS.md`. `context-system` (context plugin) is the authority on folder conventions; code-projects must still work when that plugin is absent.

## Do
- Make setup and the routing check follow the declared profile and explicit local conventions, and memory route a fact to an existing project-designated location when memory is off. Document how conflicting conventions are resolved, with no automatic migration.
- Add a lean fixture (root `AGENTS.md`, a direct route to a demo, a local authored index) and keep one for the full layout: setup and routing pass on both without creating extra files; a broken route still fails; an authored index survives refresh.

## Acceptance criteria
- `skills/context` and `skills/memory` state the profile rule, and neither requires root `INDEX.md` or `CONTEXT.md` for a lean repository.
- Both fixtures and the broken-route case run from a command in the result.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.
