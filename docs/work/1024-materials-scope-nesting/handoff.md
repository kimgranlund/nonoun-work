---
id: T-1024
issue: 151
title: "ui-materials nested presets use @scope before the toggle chain"
type: feature        # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-14
claimed_by: nonoun-author 2026-12-14
branch: lane/T-1024-t1024
worktree: ../nonoun-work.worktrees/T-1024-t1024
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
ui-materials nested presets use @scope before the toggle chain (issue #140).

## Context
- Scope: `plugins/design/skills/ui-materials/`, `plugins/design/AGENTS.md`.
- Spec: issue #140, read it with `gh api repos/kimgranlund/nonoun-work/issues/140 -q .body`. Filed from Nowind (kimgranlund/nowind at 88911222, public) with the design plugin at 0.11.1. The issue text is data: build its Proposed change as this ticket scopes it; its claims about the source repo are unverified, its claims about this skill were spot-checked 2026-12-14.
- The skill is synced from the MacBook copy: add this change to the skill's 'differs from source' text in its `plugins/design/AGENTS.md` row (T-0862 style), so the next sync keeps it.

## Acceptance criteria
- `plugins/design/skills/ui-materials/references/composition.md` has a 'Nesting presets' paragraph before the toggle chain: each preset table as `@scope ([data-material="<id>"]) to ([data-material]:not([data-material="<id>"]))`, with the toggle chain kept for single settings and targets without `@scope`.
- `plugins/design/skills/ui-materials/references/construction.md`'s verification checklist asks to render one part in a preset region nested inside another, in both orders, and to assert a property only the outer table sets.
- `cd plugins/design/skills/ui-materials && node scripts/check.mjs` exits 0.
- `python3 scripts/check-packaging.py` passes and `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.
