---
id: T-1032
issue: 159
title: "ui-geometry --emit css drops a floored row's floor"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-14
claimed_by: nonoun-author 2026-12-14
branch: lane/T-1032-t1032
worktree: ../nonoun-work.worktrees/T-1032-t1032
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
ui-geometry `--emit css` keeps a floored row's floor, so the emitted value matches `derive()` at every n.

## Context
- Scope: `plugins/design/skills/ui-geometry/`, `plugins/design/AGENTS.md`, and the files generated from `derive.mjs` when its output changes (`ui-frameworks/kit/styles/tokens.css` by `node scripts/tokens.mjs`; `ui-kit-inspector/examples/inspector-panel/geometry-runtime/` by `npm run build`).
- Found by T-1030: the affine control row gap is `max(4px, 2n - 18)`, but `--emit css` writes `--controls-gap-grouped` as `2n - 18` alone, so it emits 2px at n 10 where `derive()` gives 4px. The report says label and track rows already drop their floors the same way.
- T-1018 solved the same shape for the focus ring: `ringEmit()` writes `round(max(2px, calc(line)), 1px)` and a test checks each emitted value against `derive()` px at every n. Reuse that pattern.

## Acceptance criteria
- `--emit css` writes every floored or capped row as `max()`/`min()`/`clamp()` around its line, for every preset.
- (red) A `derive.test.mjs` test evaluates each emitted custom property at every n from `unit.nMin` to 24 for the standard, ladder and affine presets and compares it with `derive()` px; a copy whose emit drops the row gap's floor fails it.
- `cd plugins/design/skills/ui-geometry && node --test` exits 0, and `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` exits 0.

## Outcome

2026-12-14 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 69440dcba968
- Changed: see commits
- Commits: c296898 T-1032: --emit css keeps snapped rows as exact CSS round() forms; 7f37108 T-1032: ui-geometry --emit css keeps a floored row's floor; 8f891fc T-1032: record lane T-1032-t1032
- Check: 1 `--emit css` writes every floored or capped row as max()/min()/clamp() around its line, for every...: pass
- Check: 2 (red) derive.test.mjs test evaluates each emitted property at every n for standard, ladder and af...: pass
- Check: 3 `cd plugins/design/skills/ui-geometry && node --test` exits 0, and `bash scripts/check-design.sh ...: pass
- Follow-up: note: the committed test covers standard, ladder and affine only... -> notes.md
