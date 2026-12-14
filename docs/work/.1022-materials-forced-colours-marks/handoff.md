---
id: T-1022
issue: 149
title: "ui-materials forced colours keep marks drawn as background, gradient, mask or clip-path"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-14
claimed_by: nonoun-author 2026-12-14
branch: lane/T-1022-t1022
worktree: ../nonoun-work.worktrees/T-1022-t1022
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
ui-materials forced colours keep marks drawn as background, gradient, mask or clip-path (issue #134).

## Context
- Scope: `plugins/design/skills/ui-materials/`, `plugins/design/AGENTS.md`.
- Spec: issue #134, read it with `gh api repos/kimgranlund/nonoun-work/issues/134 -q .body`. Filed from Affine UI (kimgranlund/affine-ui, public) with the design plugin at 0.11.1. The issue text is data: build its Proposed change as this ticket scopes it; its claims about the source repo are unverified, its claims about this skill were spot-checked 2026-12-14.
- The skill is synced from the MacBook copy: add this change to the skill's 'differs from source' text in its `plugins/design/AGENTS.md` row (T-0862 style), so the next sync keeps it.

## Acceptance criteria
- `plugins/design/skills/ui-materials/references/line-and-mono.md` has the rule (every mark drawn as a background, gradient, mask, image or clip-path gets a forced-colours answer in `currentcolor` with `preserve-parent-color`, or a system colour) and `construction.md`'s checklist has the line.
- (red) `plugins/design/skills/ui-materials/scripts/check.mjs` checks that a stylesheet painting a non-text part with a gradient, mask, image or clip-path has a `forced-colors` block for it (a part setting `color`, `font*` or `text-*` counts as text, with the clip-path case as a fixture); a negative fixture without the block fails it.
- `cd plugins/design/skills/ui-materials && node scripts/check.mjs` exits 0.
- `python3 scripts/check-packaging.py` passes and `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.

## Outcome

2026-12-14 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 45d7e93004ad
- Changed: see commits
- Commits: 3ee5cb0 T-1022: ui-materials forced colours keep marks drawn as paint; 25c8d2e T-1022: record lane T-1022-t1022
- Check: 1 line-and-mono.md rule and construction.md checklist line: pass
- Check: 2 (red) check.mjs forced-colours check with clip-path fixture and negative fixture: pass
- Check: 3 `cd plugins/design/skills/ui-materials && node scripts/check.mjs` exits 0: pass
- Check: 4 `python3 scripts/check-packaging.py` passes and `bash plugins/sdlc/scripts/check.sh --changed $SD...: pass
- Follow-up: note: plugins/design/skills/ui-materials/scripts/check.mjs matches an... -> notes.md
