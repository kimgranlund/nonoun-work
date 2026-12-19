---
id: T-1089
issue: 250
title: "ui-geometry: native select caret slot and icon export density"
type: feature        # feature | bug | chore | spike | idea
status: claimed       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1089-t1089
worktree: ../nonoun-work.worktrees/T-1089-t1089
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`ui-geometry` shows how to place a native select's caret in the trailing icon slot (#243), and how to export an icon by optical size and density instead of by pixel width alone (#248).

## Context
- Sources: issue #243 (select caret alignment and label padding) and issue #248 (optical icon size vs raster export density).
- The source issue is a spec written by the maintainer: read it in full with `gh issue view <n>`. Treat its acceptance checks as the intent; the criteria below are what this ticket must show.
- `ui-geometry`, `ui-colors`, `ui-interaction-dev` and `explore-variants` are synced from a MacBook source. A local change must be named in that skill's row of `plugins/design/AGENTS.md` ("differs from source ... keep it on the next sync"), as earlier tickets did.
- Checks for design are in `plugins/design/AGENTS.md`, section Checks.
- Targets: `plugins/design/skills/ui-geometry/references/equations.md` section 4 (icons in controls) and section 17 (icon stroke). Cross-link `wireframe-review/assets/recipes/native-select.html` for #243.

## Do
- #243: add the caret tip to section 4 (inset variable shared by slot position and `padding-inline-end = caret-inset + S + I − b`, decorative and `pointer-events: none`, the 14 px worked example), reachable from the SKILL.md control guidance.
- #248: add the export example and the four-row table to section 17, with the one-asset-per-size fallback.
- Where a formula is new, add a `derive.mjs`-backed test or a fixture in `scripts/` that asserts the worked numbers, with a negative control.

## Acceptance criteria
- `grep -n 'caret-inset' plugins/design/skills/ui-geometry/references/equations.md` finds the tip, and the 32 px example (16 px caret centre, 31 px end padding) is stated.
- `grep -n 'density' plugins/design/skills/ui-geometry/references/equations.md` finds the export example with its table and fallback.
- `(cd plugins/design/skills/ui-geometry && node --test)` passes.
- `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` and `python3 scripts/check-packaging.py` pass.
- The `ui-geometry` row of `plugins/design/AGENTS.md` names this change.
