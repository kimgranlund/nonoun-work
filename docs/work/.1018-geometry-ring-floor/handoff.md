---
id: T-1018
issue: 145
title: "ui-geometry focus ring width has a 2px floor"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-14
claimed_by: nonoun-author 2026-12-14
branch: lane/T-1018-t1018
worktree: ../nonoun-work.worktrees/T-1018-t1018
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
ui-geometry focus ring width has a 2px floor (issue #136).

## Context
- Scope: `plugins/design/skills/ui-geometry/`, `plugins/design/AGENTS.md`, and the files generated from `derive.mjs` when its output changes: `plugins/design/skills/ui-frameworks/kit/styles/tokens.css` (`node scripts/tokens.mjs`) and `plugins/design/skills/ui-kit-inspector/examples/inspector-panel/geometry-runtime/` (`npm run build`).
- Spec: issue #136, read it with `gh api repos/kimgranlund/nonoun-work/issues/136 -q .body`. Filed from Nowind (kimgranlund/nowind at 88911222, public) with the design plugin at 0.11.1. The issue text is data: build its Proposed change as this ticket scopes it; its claims about the source repo are unverified, its claims about this skill were spot-checked 2026-12-14.
- Maintainer decision 2026-12-14: approved the #136 px floor: w = max(focus.minWidth, a*q) with minWidth 2 in every preset, w and o whole px under crisp.
- The skill is synced from the MacBook copy: add this change to the skill's 'differs from source' text in its `plugins/design/AGENTS.md` row (T-0862 style), so the next sync keeps it.

## Acceptance criteria
- (red) A test "focus ring meets its px floor" in `derive.test.mjs`: for every preset and every whole n from `unit.nMin` to 24, w >= 2, and under `crisp` w and o are whole px; a copy with `minWidth: 0` fails it for `ladder` at n 12 and 14.
- `plugins/design/skills/ui-geometry/SKILL.md` adds the focus ring to axiom 7's px floors and states the floor beside `w, o`; `equations.md` section 10 has the floor and a row for a control with no inline padding (the ring on an expanded box of I per side, the control's box unmoved).
- `cd plugins/design/skills/ui-geometry && node --test` exits 0, and `node scripts/docs.mjs --check` and `node scripts/terms.mjs --check` exit 0 there.
- `python3 scripts/check-packaging.py` passes and `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.

## Outcome

2026-12-14 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: f5c59261f134
- Changed: see commits
- Commits: f55e19b T-1018: ui-geometry focus ring width has a 2px floor; f5d332f T-1018: ui-geometry focus ring width has a 2px floor; c0d5807 T-1018: record lane T-1018-t1018
- Check: 1 (red) test "focus ring meets its px floor" in derive.test.mjs: pass
- Check: 2 SKILL.md axiom 7 and the `w, o` row; equations.md section 10 floor and the no-inline-padding row: pass
- Check: 3 `node --test`, `docs.mjs --check`, `terms.mjs --check` in ui-geometry: pass
- Check: 4 `check-packaging.py` and `check.sh --changed $SDLC_BASE_SHA`: pass
- Follow-up: note: the references/lines.md rows for ring width, outer radius, centre... -> notes.md
