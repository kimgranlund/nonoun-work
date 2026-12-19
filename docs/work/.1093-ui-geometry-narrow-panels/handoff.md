---
id: T-1093
issue: 254
title: "ui-geometry: narrow panels stable under long labels and feedback"
type: feature        # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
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

## Outcome

2026-12-18 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: f822e817a7c5
- Changed: see commits
- Commits: 6cedf5f T-1093: ui-geometry keeps narrow panels stable under long labels and feedback; 5e188c2 T-1093: record lane T-1093-t1093
- Check: 1 `grep -n 'minmax(0, 1fr)' .../equations.md` finds the rule and `ui-content` links to it: pass
- Check: 2 The fixture's command is in the result, passes, and both negative controls fail: pass
- Check: 3 `(cd plugins/design/skills/ui-geometry && node --test)` passes: pass
- Check: 4 `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` and `python3 scripts/check-packaging.py` ...: pass
- Check: 5 The `ui-geometry` row of `plugins/design/AGENTS.md` names this change: pass
- Follow-up: note: no builder-.md exists in the artifacts dir solo lane, so no builder... -> notes.md
- Follow-up: note: the fixture goes beyond the ticket with an RTL variant and a third... -> notes.md
