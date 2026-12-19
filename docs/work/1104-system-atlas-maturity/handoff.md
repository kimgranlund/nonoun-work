---
id: T-1104
issue: 279
title: "system-atlas: capability maturity and simulated execution"
type: feature        # feature | bug | chore | spike | idea
status: claimed       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1104-t1104
worktree: ../nonoun-work.worktrees/T-1104-t1104
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`system-atlas` can show capability maturity (planned, experimental, implemented, shipped, retired) and simulated execution in its diagrams, each claim backed by evidence (#269).

## Context
- Source: issue #269 (P2).
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view <n>`. Its acceptance checks state the intent; the criteria below are what this ticket must show.
- Read `plugins/context/AGENTS.md` before editing. `context-system` is synced from a MacBook source: name each local change in its row there ("keep on the next sync"), as T-0954 and T-0996 did.
- Examples and fixtures are synthetic. Name no real product, person or private project.
- Target: `plugins/context/skills/system-atlas/` (SKILL.md and a reference; the renderer only if the legend needs it). Keep the current source and revision checks.

## Do
- Add an optional legend that survives monochrome output, and a worked example with a shipped action, an implemented change absent from the release, a simulated demo, an experiment, a planned path and a retired capability.
- Require evidence per claim: a shipped claim cites a release or distributed artifact; a simulation names the host behavior it substitutes. Show that removing the release evidence while the demo still works drops the shipped claim, and how missing evidence and stale references are reported.

## Acceptance criteria
- SKILL.md links the legend and example, and the example covers all six states and the removed-evidence case.
- `(cd plugins/context/skills/system-atlas && python3 -B scripts/test_atlas_renderer.py)` passes.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.
