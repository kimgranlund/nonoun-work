---
id: T-1049
issue: 176
title: "ui-geometry emits affine-editorial exactly and the browser check covers it"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-15
claimed_by: nonoun-author 2026-12-15
branch: lane/T-1049-t1049
worktree: ../nonoun-work.worktrees/T-1049-t1049
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
`derive.mjs --emit css --preset affine-editorial` writes every row exactly at every n the browser check covers, including the four nested corner rows #171 left approximate at 10 and 11 px (the clamp `clamp(r/2, max(r - M, M), r)`), and `check-emit-browser.mjs` checks the editorial preset like the others.

## Context
- Scope: `plugins/design/skills/ui-geometry/scripts/derive.mjs` (the emit path for nested corners), `scripts/check-emit-browser.mjs` (drop the editorial exclusion), `derive.test.mjs`, the regenerated `ui-kit-inspector/examples/inspector-panel/geometry-runtime/` (its `scripts/build.mjs`), `references/equations.md` where the approximation is described, `plugins/design/CHANGELOG.md` Unreleased.
- PR #171 (merged in 1.0.50) says: under `affine-editorial`, `--emit` marks four nested corner rows as approximate at 10 and 11 px because it cannot yet write `clamp(r/2, max(r - M, M), r)`; `derive()` and the kit agree on those rows; the browser emit check leaves editorial out for that reason.
- `standard`, `ladder` and the other affine presets must keep byte-identical `--emit css` output; `kit-parity.test.mjs` must stay green.
- outcome metric: approximate rows in `--emit css --preset affine-editorial`, before: 4.

## Acceptance criteria
- (red) `node scripts/check-emit-browser.mjs` in `skills/ui-geometry` checks `affine-editorial` and exits 0; on `v1.0.50` with only the editorial exclusion removed it exits 1 on those rows.
- `node scripts/derive.mjs --emit css --preset affine-editorial` marks no row approximate (no approximate comment or flag the emitter uses today), and `--emit css` for `standard`, `ladder`, `affine`, `affine-square-dense` is byte-identical to `v1.0.50`.
- `node --test` in `skills/ui-geometry` and `node --test examples/geometry.test.mjs` in `skills/ui-kit-inspector/examples/inspector-panel` exit 0.
- `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` exits 0.

## Outcome

2026-12-15 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: baf46bf296c4
- Changed: see commits
- Commits: d98f9c4 T-1049: ui-geometry emits affine-editorial nested corners exactly; 8f61f31 T-1049: record lane T-1049-t1049
- Check: 1 (red) check-emit-browser checks affine-editorial and exits 0; on v1.0.50 with only the exclusion ...: pass
- Check: 2 editorial emit marks no row approximate; the other four presets are byte-identical to v1.0.50: pass
- Check: 3 `node --test` in ui-geometry and `node --test examples/geometry.test.mjs` in inspector-panel exit 0: pass
- Check: 4 `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` exits 0: pass
- Follow-up: note: derive.mjs the line that throws "emit: .. -> notes.md
