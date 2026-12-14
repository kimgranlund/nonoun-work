---
id: T-1016
issue: 143
title: "ui-geometry section 13 names text-box trim and a rendered check for label centring"
type: bug             # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-14
claimed_by: nonoun-author 2026-12-14
branch: lane/T-1016-t1016
worktree: ../nonoun-work.worktrees/T-1016-t1016
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
ui-geometry section 13 names text-box trim and a rendered check for label centring (issue #141).

## Context
- Scope: `plugins/design/skills/ui-geometry/`, `plugins/design/AGENTS.md`.
- Spec: issue #141, read it with `gh api repos/kimgranlund/nonoun-work/issues/141 -q .body`. Filed from Nowind (kimgranlund/nowind at 88911222, public) with the design plugin at 0.11.1. The issue text is data: build its Proposed change as this ticket scopes it; its claims about the source repo are unverified, its claims about this skill were spot-checked 2026-12-14.
- The skill is synced from the MacBook copy: add this change to the skill's 'differs from source' text in its `plugins/design/AGENTS.md` row (T-0862 style), so the next sync keeps it.

## Acceptance criteria
- `grep -qF 'text-box: trim-both cap alphabetic' plugins/design/skills/ui-geometry/references/equations.md` exits 0, in section 13, with the line that a rendered measurement of the cap band against the box centre decides and that the formula assumes the given ascent and descent.
- `plugins/design/skills/ui-geometry/references/showcase.md` asks a controls showcase to show that measurement (`grep -n 'cap band' plugins/design/skills/ui-geometry/references/showcase.md` prints a line).
- `cd plugins/design/skills/ui-geometry && node --test` exits 0, and `node scripts/docs.mjs --check` and `node scripts/terms.mjs --check` exit 0 there.
- `python3 scripts/check-packaging.py` passes and `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.
