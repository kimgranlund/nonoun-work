---
id: T-1036
issue: 163
title: "ui-geometry emit checked in headless Chrome"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-14
claimed_by: nonoun-author 2026-12-14
branch: lane/T-1036-t1036
worktree: ../nonoun-work.worktrees/T-1036-t1036
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
`ui-geometry --emit css` is checked in a real browser: every emitted variable, resolved by headless Chrome, equals `derive()` at each n under `standard`, `ladder` and `affine`.

## Context
- Scope: `plugins/design/skills/ui-geometry/` (a new check script or test, its README line), `scripts/check-design.sh` (one CHECKS row), `plugins/design/AGENTS.md` ui-geometry row.
- T-1032 (#159) made rounded rows exact `round()`/`mod()`/`clamp()`/`max()`/`min()` forms. Its no-loss test used a JavaScript evaluator of the CSS math, not a browser (release 1.0.47 report, Still UNVERIFIED).
- Headless Chrome is found the way `ui-showcase-bento/scripts/check-fixtures.mjs` finds it (the Playwright cache, no Playwright import). Resolve each variable through a probe element (for example `width: var(--x)` read with `getComputedStyle`) and print the values as JSON with `--dump-dom` or a script.
- A machine with no Chrome makes the check exit 0 with a `skip: no chrome` line, so CI without Chrome stays green; say so in its usage text.
- outcome metric: the new check, before: absent.

## Acceptance criteria
- (red) The new check exits 0 on main's emit and exits non-zero on a copy where one emitted rounded row is changed (for example `round(` replaced by `round(up,`); the report shows both runs.
- It covers every n from `nMin` to 24 for the three presets and names any variable whose browser value differs from `derive()` by more than 0.01px.
- `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` exits 0 and runs the new check.

## Outcome

2026-12-14 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: ceab65034b68
- Changed: see commits
- Commits: 3bd1f00 T-1036: ui-geometry emit checked in headless Chrome; emit wraps scaled snaps in calc(); e644da5 T-1036: record lane T-1036-t1036
- Check: 1 (red) The new check exits 0 on main's emit and exits non-zero on a copy with one emitted rounded ...: pass
- Check: 2 Covers every n from nMin to 24 for the three presets and names any variable differing by more tha...: pass
- Check: 3 `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` exits 0 and runs the new check: pass
- Follow-up: note: plugins/design/skills/ui-geometry/SKILL.md Commands and Files... -> notes.md
- Follow-up: note: the derive.mjs fix is a real emit bug 2 round.. -> notes.md
