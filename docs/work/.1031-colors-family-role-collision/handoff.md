---
id: T-1031
issue: 158
title: "ui-colors refuses a family name that collides with a role name"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-14
claimed_by: nonoun-author 2026-12-14
branch: lane/T-1031-t1031
worktree: ../nonoun-work.worktrees/T-1031-t1031
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
ui-colors refuses a family name that collides with a role name, so `--colors-<family>-on-solid` never shadows a role's variable.

## Context
- Scope: `plugins/design/skills/ui-colors/`, `plugins/design/AGENTS.md`.
- Found by T-1027 (issue #137): family files now carry `--colors-<family>-on-solid`. A `familyNames` rename to a role name such as `primary` would write `--colors-primary-on-solid` into a family file, colliding with the role's variable in `index.css`. Nothing guards it today.

## Acceptance criteria
- `scripts/families.mjs` (or the system build that reads `familyNames`) exits 2 with a message naming the family and the role when a family name equals a role name.
- (red) `scripts/check.mjs` holds a control that renames one family to `primary` and expects the refusal.
- `cd plugins/design/skills/ui-colors && node scripts/check.mjs` exits 0.

## Outcome

2026-12-14 · lane: full L1 · verdict: pass · verifier: verifier-L1 (opus) · base: b004fd708087
- Changed: see commits
- Commits: d5b5f79 T-1031: ui-colors refuses a family name that collides with a role name; b09027d T-1031: record lane T-1031-t1031
- Check: 1 system build exits 2 naming the family and the role: pass
- Check: 2 (red) check.mjs control renaming a family to primary: pass
- Check: 3 `node scripts/check.mjs` exits 0: pass
