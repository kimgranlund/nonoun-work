---
id: T-1091
issue: 252
title: "ui-interaction-dev: guard async results and timers by ownership"
type: feature        # feature | bug | chore | spike | idea
status: claimed       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1091-t1091
worktree: ../nonoun-work.worktrees/T-1091-t1091
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`ui-interaction-dev` has a worked rule that an async result or a feedback timer applies only while its operation still owns the target, so an older operation never overwrites a newer one (#246).

## Context
- Source: issue #246.
- The source issue is a spec written by the maintainer: read it in full with `gh issue view <n>`. Treat its acceptance checks as the intent; the criteria below are what this ticket must show.
- `ui-geometry`, `ui-colors`, `ui-interaction-dev` and `explore-variants` are synced from a MacBook source. A local change must be named in that skill's row of `plugins/design/AGENTS.md` ("differs from source ... keep it on the next sync"), as earlier tickets did.
- Checks for design are in `plugins/design/AGENTS.md`, section Checks.
- Target: `plugins/design/skills/ui-interaction-dev/references/spec.json` and the Markdown generated from it; follow SKILL.md "Rules of the spec" (separate obligations, anonymous dated evidence).

## Do
- Add the obligations (operation identity tied to target and options, ownership checked before success, failure or cleanup, ownership invalidated on target change or close, transient feedback with its own lifetime) to spec.json, then regenerate the Markdown.
- Add a `node --test` case with controllable promises and a fake clock: A resolves after B starts and only B commits; A's timer expiry keeps B's confirmation. Include the phase-only guard as a negative control that fails.

## Acceptance criteria
- `(cd plugins/design/skills/ui-interaction-dev && node scripts/spec.mjs --check)` passes.
- `(cd plugins/design/skills/ui-interaction-dev && node --test)` passes, and the phase-only control is shown to fail.
- `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` and `python3 scripts/check-packaging.py` pass.
- The `ui-interaction-dev` row of `plugins/design/AGENTS.md` names this change.
