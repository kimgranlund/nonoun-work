---
id: T-1093
issue: 254
title: "ui-geometry: narrow panels stable under long labels and feedback"
type: feature        # feature | bug | chore | spike | idea
status: claimed       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1093-t1093
worktree: ../nonoun-work.worktrees/T-1093-t1093
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`ui-geometry` keeps narrow panels and their actions stable under long unbroken labels and changing feedback (#245).

## Context
- Source: issue #245.
- The source issue is a spec written by the maintainer: read it in full with `gh issue view <n>`. Treat its acceptance checks as the intent; the criteria below are what this ticket must show.
- `ui-geometry`, `ui-colors`, `ui-interaction-dev` and `explore-variants` are synced from a MacBook source. A local change must be named in that skill's row of `plugins/design/AGENTS.md` ("differs from source ... keep it on the next sync"), as earlier tickets did.
- Checks for design are in `plugins/design/AGENTS.md`, section Checks.
- Targets: `plugins/design/skills/ui-geometry/references/equations.md` control and fluid sizing, linked to "Widths that hold" in `plugins/design/skills/ui-content/SKILL.md`.

## Do
- Add the rules: `min-inline-size: 0` along the ancestor chain with a `minmax(0, 1fr) auto` track, metadata and actions protected and stacked when they no longer fit, `overflow-wrap: anywhere` for details with the full value kept accessible on truncation, reserved feedback room or an anchored action row.
- Add a headless fixture for the 300 px panel (400-character identifier, short hint replaced by two-line success) that measures horizontal overflow and the action's position, with the two negative controls (shrink rule removed; overflow hidden on the panel only) failing. Put it in `CHECKS` or `SKIPS` of `scripts/check-design.sh` per the Checks section.

## Acceptance criteria
- `grep -n 'minmax(0, 1fr)' plugins/design/skills/ui-geometry/references/equations.md` finds the rule, and `ui-content` links to it.
- The fixture's command is in the result, passes, and both negative controls fail.
- `(cd plugins/design/skills/ui-geometry && node --test)` passes.
- `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` and `python3 scripts/check-packaging.py` pass.
- The `ui-geometry` row of `plugins/design/AGENTS.md` names this change.
