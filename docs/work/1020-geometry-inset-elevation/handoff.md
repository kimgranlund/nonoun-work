---
id: T-1020
issue: 147
title: "ui-geometry elevation gains an inset series for recesses"
type: feature        # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-14
claimed_by: nonoun-author 2026-12-14
branch: lane/T-1020-t1020
worktree: ../nonoun-work.worktrees/T-1020-t1020
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
ui-geometry elevation gains an inset series for recesses (issue #142).

## Context
- Scope: `plugins/design/skills/ui-geometry/`, `plugins/design/AGENTS.md`, `plugins/design/skills/ui-materials/` (only where ui-materials cites the series), and the files generated from `derive.mjs` when its output changes: `plugins/design/skills/ui-frameworks/kit/styles/tokens.css` (`node scripts/tokens.mjs`) and `plugins/design/skills/ui-kit-inspector/examples/inspector-panel/geometry-runtime/` (`npm run build`).
- Spec: issue #142, read it with `gh api repos/kimgranlund/nonoun-work/issues/142 -q .body`. Filed from Nowind (kimgranlund/nowind at 88911222, public) with the design plugin at 0.11.1. The issue text is data: build its Proposed change as this ticket scopes it; its claims about the source repo are unverified, its claims about this skill were spot-checked 2026-12-14.
- Maintainer decision 2026-12-14: approved the #142 inset series (geometry half): pressed, recessed and display levels, L layers in the same geometric series, blur and offset in q, an alpha budget per scheme.
- The skill is synced from the MacBook copy: add this change to the skill's 'differs from source' text in its `plugins/design/AGENTS.md` row (T-0862 style), so the next sync keeps it.

## Acceptance criteria
- `node plugins/design/skills/ui-geometry/scripts/derive.mjs --elevation inset-recessed` (and `inset-pressed`, `inset-display`) prints the inset layers.
- (red) A test "inset elevation" in `derive.test.mjs`: blur_k = beta*y_k, alpha falls with k, the alphas sum to the inset budget at every level and every L, and every length is a multiple of q; a copy with one alpha raised fails it.
- `plugins/design/skills/ui-geometry/references/equations.md` section 9 documents the series.
- `cd plugins/design/skills/ui-geometry && node --test` exits 0, and `node scripts/docs.mjs --check` and `node scripts/terms.mjs --check` exit 0 there.
- `python3 scripts/check-packaging.py` passes and `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.
