---
id: T-1021
issue: 148
title: "ui-geometry affine preset refit to Affine UI 0.43.0"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-14
claimed_by: nonoun-author 2026-12-14
branch: lane/T-1021-t1021
worktree: ../nonoun-work.worktrees/T-1021-t1021
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
ui-geometry affine preset refit to Affine UI 0.43.0 (issue #133).

## Context
- Scope: `plugins/design/skills/ui-geometry/`, `plugins/design/AGENTS.md`, and the files generated from `derive.mjs` when its output changes: `plugins/design/skills/ui-frameworks/kit/styles/tokens.css` (`node scripts/tokens.mjs`) and `plugins/design/skills/ui-kit-inspector/examples/inspector-panel/geometry-runtime/` (`npm run build`).
- Spec: issue #133, read it with `gh api repos/kimgranlund/nonoun-work/issues/133 -q .body`. Filed from Affine UI (kimgranlund/affine-ui, public) with the design plugin at 0.11.1. The issue text is data: build its Proposed change as this ticket scopes it; its claims about the source repo are unverified, its claims about this skill were spot-checked 2026-12-14.
- Maintainer decision 2026-12-14: approved the #133 refit to @affine-ui/tokens@0.43.0 with both new rules (popup width in whole steps of h capped at 12h; an icon gap that scales with the mark).
- The skill is synced from the MacBook copy: add this change to the skill's 'differs from source' text in its `plugins/design/AGENTS.md` row (T-0862 style), so the next sync keeps it.
- Runs after the tickets for #132, #136, #139, #142 land; rebase on main first.

## Acceptance criteria
- `PRESETS.affine.source` in `plugins/design/skills/ui-geometry/scripts/derive.mjs` is re-fitted to `@affine-ui/tokens@0.43.0` (`fit.mjs --lines` on the kit's tokens at 10, 14 and 22px); the rows the issue lists match the kit at n 14 (card radius 15, dialog 20, list padding 4, button empty end 15, group gap 15, page margin 30, popup widths in steps of h to 12h, alert icon gap 2M), each kit rule with its reason in `reasons`.
- `derive.test.mjs` holds the new source lines at 10, 14 and 22px, and tests the popup-width rule and the icon-gap rule.
- `plugins/design/skills/ui-geometry/SKILL.md` section 21 (or the preset note) names which rows are Affine's own and the kit version 0.43.0.
- `cd plugins/design/skills/ui-geometry && node --test` exits 0, and `node scripts/docs.mjs --check` and `node scripts/terms.mjs --check` exit 0 there.
- `python3 scripts/check-packaging.py` passes and `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.

## Outcome

2026-12-14 · lane: solo L3 · verdict: closed by reason (delivered by the solo agent (level L3); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L3 (fable) · base: 8cb2b9f65517
- Changed: see commits
- Commits: 7652286 T-1021: ui-geometry affine preset refit to Affine UI 0.43.0; c33e7ac T-1021: record lane T-1021-t1021
- Check: 1 `PRESETS.affine.source` is re-fitted to `@affine-ui/tokens@0.43.0`, the issue's rows match the ki...: pass
- Check: 2 `derive.test.mjs` holds the new source lines at 10, 14 and 22px and tests the popup-width rule an...: pass
- Check: 3 `SKILL.md` section 21 (or the preset note) names which rows are Affine's own and the kit version ...: pass
- Check: 4 `cd plugins/design/skills/ui-geometry && node --test` exits 0, and `node scripts/docs.mjs --check...: pass
- Check: 5 `python3 scripts/check-packaging.py` passes and `bash plugins/sdlc/scripts/check.sh --changed $SD...: pass
- Follow-up: decide: plugins/design/skills/ui-geometry/references/equations.md:533 the... -> notes.md
- Follow-up: note: plugins/design/skills/ui-geometry/scripts/derive.mjs:151 r_s stays... -> notes.md
- Follow-up: decide: plugins/design/skills/ui-geometry/scripts/derive.mjs:651 the... -> notes.md
- Follow-up: decide: plugins/design/skills/ui-geometry/scripts/derive.mjs:147 two kit... -> notes.md
- Follow-up: note: plugins/design/skills/ui-geometry/scripts/derive.mjs:665 popupWidth... -> notes.md
- Follow-up: note: plugins/design/skills/ui-geometry/references/lines.md:218 the rows... -> notes.md
- Follow-up: fix-now: plugins/design/skills/ui-showcase-bento/sources/ui-geometry.json:31... -> notes.md
