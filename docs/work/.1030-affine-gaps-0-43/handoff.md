---
id: T-1030
issue: 157
title: "ui-geometry affine control row gap and surface gap match Affine UI 0.43.0"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-14
claimed_by: nonoun-author 2026-12-14
branch: lane/T-1030-t1030
worktree: ../nonoun-work.worktrees/T-1030-t1030
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
ui-geometry's affine preset matches Affine UI 0.43.0 on the control row gap and the gap between surfaces.

## Context
- Scope: `plugins/design/skills/ui-geometry/`, `plugins/design/AGENTS.md`, and the files generated from `derive.mjs` when its output changes (`ui-frameworks/kit/styles/tokens.css` by `node scripts/tokens.mjs`; `ui-kit-inspector/examples/inspector-panel/geometry-runtime/` by `npm run build`).
- Found by T-1021 (issue #133), outside that issue's rows: at n 14 the kit's control row gap is max(2M, 4px) = 10 against 5 here, and its gap between surfaces is H = 30 against G = 10 here. Report: `.sdlc/runtime/tasks/1021-geometry-affine-refit/1021-solo-L3.md`, Open.
- Get the kit with `npm pack @affine-ui/tokens@0.43.0` into a scratch dir and read it as data; never run its scripts.

## Acceptance criteria
- `PRESETS.affine.source` gives the control row gap and the gap between surfaces as the kit's lines at 10, 14 and 22px (`fit.mjs --lines`), and `derive.test.mjs` asserts them.
- `references/equations.md` section 21 lists both rows as Affine's own.
- `cd plugins/design/skills/ui-geometry && node --test` exits 0, and `node scripts/docs.mjs --check` and `node scripts/terms.mjs --check` exit 0 there.

## Outcome

2026-12-14 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 2c6b3e8bcaf0
- Changed: see commits
- Commits: 8948c20 T-1030: ui-geometry affine control row gap and surface gap match Affine UI 0.43.0; f5e2864 T-1030: record lane T-1030-t1030
- Check: 1 `PRESETS.affine.source` gives the control row gap and the surface gap as the kit's lines at 10, 1...: pass
- Check: 2 `references/equations.md` section 21 lists both rows as Affine's own: pass
- Check: 3 `node --test`, `docs.mjs --check` and `terms.mjs --check` exit 0 in `plugins/design/skills/ui-geo...: pass
- Follow-up: note: the first criterion says "the kit's lines .. -> notes.md
