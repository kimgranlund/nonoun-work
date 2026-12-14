---
id: T-1034
issue: 161
title: "check-design.sh --changed misses skills that read another skill's code"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-14
claimed_by: nonoun-author 2026-12-14
branch: lane/T-1034-t1034
worktree: ../nonoun-work.worktrees/T-1034-t1034
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
`scripts/check-design.sh --changed` reruns every skill whose check reads a changed skill's code, not only ui-geometry's `derive.mjs` readers.

## Context
- Scope: `scripts/check-design.sh`.
- Found by T-1028: ui-materials' `check.mjs` runs ui-colors' `system.mjs`, but a ui-colors change selects only ui-colors. Today only `ui-geometry/scripts/derive.mjs` has dependents (found by `git grep`).
- Generalise: a changed file under skill A selects every skill B whose `.mjs` or `.js` code names a path inside A (`git grep` over each skill's scripts), not a hand list.

## Acceptance criteria
- In a scratch clone, a ui-colors `scripts/system.mjs` edit makes `--changed` run the ui-colors and ui-materials checks; a ui-geometry `derive.mjs` edit still runs the same skills as before.
- (red) A ui-colors-only change in a scratch clone runs ui-materials; the base gate does not.
- `bash scripts/check-design.sh` exits 0 on main.

## Outcome

2026-12-14 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 483dfb40610a
- Changed: see commits
- Commits: e861d01 T-1034: check-design.sh --changed selects skills that read a changed skill's code; 3d9439f T-1034: record lane T-1034-t1034
- Check: 1 ui-colors system.mjs edit runs ui-colors and ui-materials; derive.mjs edit runs the same skills a...: pass
- Check: 2 (red) ui-colors-only change runs ui-materials; base gate does not: pass
- Check: 3 `bash scripts/check-design.sh` exits 0: pass
- Follow-up: note: scripts/check-design.sh --changed now also selects ui-frameworks... -> notes.md
