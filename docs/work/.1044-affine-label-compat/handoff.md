---
id: T-1044
issue: 172
title: "ui-geometry keeps the affine label tokens and refuses the old tier field"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-15
claimed_by: nonoun-author 2026-12-15
branch: lane/T-1044-t1044
worktree: ../nonoun-work.worktrees/T-1044-t1044
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
After #171, `derive.mjs --emit css --preset affine` still writes `--unit-type-label` and `--unit-type-label-line` (as aliases of the matching new affine role, so the four ui-frameworks components that read them keep a value), and `fit.mjs` refuses a `lengths.json` row that still carries the old `tier` field with exit 2 and a message naming `stratum`, as `--tier` already does.

## Context
- Scope: `plugins/design/skills/ui-geometry/scripts/derive.mjs`, `scripts/fit.mjs`, their tests (`derive.test.mjs`, `fit.test.mjs`), the regenerated `ui-kit-inspector/examples/inspector-panel/geometry-runtime/` (its `scripts/build.mjs`), `SKILL.md` or `references/equations.md` where the affine type names are listed, and `plugins/design/CHANGELOG.md` `## [Unreleased]` (one Changed line naming the #171 breaking changes: row field `tier` to `stratum`, `--tier` exits 2, affine type roles re-derived, plus this fix).
- PR #171 review (2026-12-15): on main `node scripts/derive.mjs --emit css --preset affine | grep -c '^\s*--unit-type-label:'` prints 1 before #171 and 0 after; `ui-frameworks/kit/components/{badge,calendar,grid,stepper}/*.css` read `--unit-type-label` and grid reads `--unit-type-label-line`.
- `fit.mjs:138` reads only `l.stratum`; a row with `"tier": "collections"` is counted under controls with no message.
- The standard and ladder presets must stay value-identical (they only gained border rows in #171); `wireframe-review/scripts/generate-geometry.mjs --check` and the kit-parity test must stay green.
- outcome metric: affine emit lines for `--unit-type-label`, before: 0.

## Acceptance criteria
- (red) `node scripts/derive.mjs --emit css --preset affine | grep -cE '^\s+--unit-type-label(-line)?:'` in `skills/ui-geometry` prints 2, and a new `derive.test.mjs` case asserts both names resolve under affine; the same case fails on the merge commit `d21c94a15`.
- (red) A new `fit.test.mjs` case runs `fit.mjs` on a lengths file with a `"tier"` row and asserts exit 2 with `stratum` in stderr; it fails on `d21c94a15`.
- `node --test` in `skills/ui-geometry` and `node --test examples/geometry.test.mjs` in `skills/ui-kit-inspector/examples/inspector-panel` exit 0.
- `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` exits 0.

## Outcome

2026-12-15 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 6a3737649f96
- Changed: see commits
- Commits: 640d8da T-1044: ui-geometry keeps the affine label tokens and refuses the old tier field; ea80129 T-1044: record lane T-1044-t1044
- Check: 1 (red) affine emit has two label lines and a new derive.test.mjs case asserts both resolve, failin...: pass
- Check: 2 (red) new fit.test.mjs case runs fit.mjs on a lengths file with a tier row, asserts exit 2 with s...: pass
- Check: 3 `node --test` in ui-geometry and `node --test examples/geometry.test.mjs` in ui-kit-inspector/exa...: pass
- Check: 4 `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` exits 0: pass
- Follow-up: note: plugins/design/skills/ui-geometry/scripts/derive.test.mjs and... -> notes.md
