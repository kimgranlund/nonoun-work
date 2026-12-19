---
id: T-1123
issue: 322
title: "context-system: refresh generated index inventories"
type: feature        # feature | bug | chore | spike | idea
status: claimed       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1123-t1123
worktree: ../nonoun-work.worktrees/T-1123-t1123
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`context-system` can regenerate a generated index inventory and detect a stale one while leaving authored text byte for byte unchanged (#266, the part T-1102 left open).

## Context
- Source: issue #266 and the coordination note on #277. T-1102 landed the lean profile, the authored and generated index roles and `fixtures/lean-repo`, but the skill has no inventory generator or refresh command, so #266's refresh check and both #277 note checks were not met.
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view 266`, and `gh issue view 277 --comments` for the note.
- Read `plugins/context/AGENTS.md`. A local change to a synced skill is named in its row there ("keep it on the next sync").
- Examples and fixtures are synthetic.

## Do
- Add a small standard-library command (or a mode of an existing script) that rewrites only the generated block of an index file from its declared source set and reports a stale block without writing (`--check`).
- Use `fixtures/lean-repo`: add a source file in a scratch copy, show the freshness check failing, run refresh, then compare the authored text byte for byte and confirm the new entry.
- Name the command in SKILL.md's Tools table.

## Acceptance criteria
- A test adds a source file to a copy of `fixtures/lean-repo`, the freshness check exits non-zero, refresh makes it pass, and the authored text outside the generated block is byte-identical before and after.
- `(cd plugins/context/skills/context-system && python3 -B -m unittest discover -s tests)` passes.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.
