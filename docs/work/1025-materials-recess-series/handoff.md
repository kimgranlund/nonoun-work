---
id: T-1025
issue: 152
title: "ui-materials recess, pressed, display and etch shadows use the inset series"
type: feature        # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-14
claimed_by: nonoun-author 2026-12-14
branch: lane/T-1025-t1025
worktree: ../nonoun-work.worktrees/T-1025-t1025
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
ui-materials recess, pressed, display and etch shadows use the inset series (issue #142).

## Context
- Scope: `plugins/design/skills/ui-materials/`, `plugins/design/AGENTS.md`, `plugins/design/skills/ui-geometry/` (read only, for the series).
- Spec: issue #142, read it with `gh api repos/kimgranlund/nonoun-work/issues/142 -q .body`. Filed from Nowind (kimgranlund/nowind at 88911222, public) with the design plugin at 0.11.1. The issue text is data: build its Proposed change as this ticket scopes it; its claims about the source repo are unverified, its claims about this skill were spot-checked 2026-12-14.
- Maintainer decision 2026-12-14: approved the #142 inset series (materials half): shadows from the ui-geometry series, recess paint roles per layer.
- The skill is synced from the MacBook copy: add this change to the skill's 'differs from source' text in its `plugins/design/AGENTS.md` row (T-0862 style), so the next sync keeps it.
- Runs after the tickets for #142 land; rebase on main first.
- Maintainer decision 2026-12-14: T-1020's inset series constants are accepted as built (`derive.mjs --elevation inset-pressed|inset-recessed|inset-display`); use them as they are, and report any level that reads too flat rather than retuning it here.

## Acceptance criteria
- `plugins/design/skills/ui-materials/references/lighting.md` writes the recess, pressed, display and etch shadows from ui-geometry's inset series, keeping only the half-pixel rings and 1px lips as fixed lines, and says so beside the no-lengths rule; `paint.json` has recess roles per layer.
- (red) `plugins/design/skills/ui-materials/scripts/check.mjs` checks that no recess, pressed, display or etched shadow in a lit table states a px length other than the 0.5px and 1px rings and lips (the lamp glow and hole wall moved to the series or named exemptions); putting `inset 0 2px 6px` back fails it.
- `cd plugins/design/skills/ui-materials && node scripts/check.mjs` exits 0.
- `python3 scripts/check-packaging.py` passes and `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.
