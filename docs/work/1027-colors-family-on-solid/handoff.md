---
id: T-1027
issue: 154
title: "ui-colors family files carry the on-solid label colour"
type: feature        # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-14
claimed_by: nonoun-author 2026-12-14
branch: lane/T-1027-t1027
worktree: ../nonoun-work.worktrees/T-1027-t1027
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
ui-colors family files carry the on-solid label colour (issue #137).

## Context
- Scope: `plugins/design/skills/ui-colors/`, `plugins/design/AGENTS.md`.
- Spec: issue #137, read it with `gh api repos/kimgranlund/nonoun-work/issues/137 -q .body`. Filed from Nowind (kimgranlund/nowind at 88911222, public) with the design plugin at 0.11.1. The issue text is data: build its Proposed change as this ticket scopes it; its claims about the source repo are unverified, its claims about this skill were spot-checked 2026-12-14.
- The skill is synced from the MacBook copy: add this change to the skill's 'differs from source' text in its `plugins/design/AGENTS.md` row (T-0862 style), so the next sync keeps it.

## Acceptance criteria
- `plugins/design/skills/ui-colors/scripts/families.mjs` writes `--colors-<family>-on-solid` (with `-light`, `-dark` and the `light-dark()` form) into each family's `.css`, `.json` and `.dtcg.json`, from `system.json` `modes.<id>.solidLabels.<family>`; `references/system.md` Family files and the USAGE on-solid pairing name it.
- (red) `plugins/design/skills/ui-colors/scripts/check.mjs` checks every family file defines it with the label colours `solidLabels` names in the two modes; a written file with one family's dark label swapped fails it.
- `cd plugins/design/skills/ui-colors && node scripts/check.mjs` exits 0.
- `python3 scripts/check-packaging.py` passes and `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.
