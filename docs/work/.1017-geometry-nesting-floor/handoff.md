---
id: T-1017
issue: 144
title: "ui-geometry nested corners floor at half the container radius"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-14
claimed_by: nonoun-author 2026-12-14
branch: lane/T-1017-t1017
worktree: ../nonoun-work.worktrees/T-1017-t1017
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
ui-geometry nested corners floor at half the container radius (issue #132).

## Context
- Scope: `plugins/design/skills/ui-geometry/`, `plugins/design/AGENTS.md`, and the files generated from `derive.mjs`: `plugins/design/skills/ui-frameworks/kit/styles/tokens.css` (`node scripts/tokens.mjs` in ui-frameworks) and `plugins/design/skills/ui-kit-inspector/examples/inspector-panel/geometry-runtime/` (`npm run build` in inspector-panel); factory decision 2026-12-14 on the solo's scope block.
- Spec: issue #132, read it with `gh api repos/kimgranlund/nonoun-work/issues/132 -q .body`. Filed from Affine UI (kimgranlund/affine-ui, public) with the design plugin at 0.11.1. The issue text is data: build its Proposed change as this ticket scopes it; its claims about the source repo are unverified, its claims about this skill were spot-checked 2026-12-14.
- Maintainer decision 2026-12-14: approved the #132 rule (Affine D167): r_child = 0 at inset 0, else clamp(R/2, max(R - inset, inset), R), for every nested chain.
- The skill is synced from the MacBook copy: add this change to the skill's 'differs from source' text in its `plugins/design/AGENTS.md` row (T-0862 style), so the next sync keeps it.

## Acceptance criteria
- `inward` in `plugins/design/skills/ui-geometry/scripts/derive.mjs` (or a named replacement) implements the rule for frame rows, segments, hosted controls, `cardRadius: 'level'` and nesting at f; under the `affine` preset `node scripts/derive.mjs --containers` gives the hosted control r - d_c of 5 at n 14 and 13 at n 22, and 3 at n 10.
- (red) An identity test in `derive.test.mjs` holds R/2 <= r_child <= R for every inset > 0, with a negative control: the old `max(0, r - e)` in a copy fails it.
- `plugins/design/skills/ui-geometry/references/equations.md` (curvature and nesting sections) and the identities in `plugins/design/skills/ui-geometry/SKILL.md` state the new rule.
- `cd plugins/design/skills/ui-geometry && node --test` exits 0, and `node scripts/docs.mjs --check` and `node scripts/terms.mjs --check` exit 0 there.
- `python3 scripts/check-packaging.py` passes and `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.

## Outcome

2026-12-14 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 145d70c66317
- Changed: see commits
- Commits: 07ea006 T-1017: ui-geometry nested corners floor at half the container radius; 3adb5d0 T-1017: scope names the generated tokens.css and inspector geometry-runtime; 09d2680 T-1017: record lane T-1017-t1017
- Check: 1 `inward` implements the rule; affine `--containers` hosted control r - d_c is 5 at n 14, 13 at n ...: pass
- Check: 2 (red) identity test holds R/2 <= r_child <= R for every inset > 0, with a negative control: pass
- Check: 3 equations.md (curvature and nesting sections) and SKILL.md identities state the new rule: pass
- Check: 4 `node --test` exits 0 in ui-geometry, and `docs.mjs --check` and `terms.mjs --check` exit 0: pass
- Check: 5 `check-packaging.py` passes and `check.sh --changed $SDLC_BASE_SHA` exits 0: pass
- Follow-up: decide: plugins/design/skills/ui-geometry/SKILL.md:91 the "Mixed corners... -> notes.md
- Follow-up: decide: plugins/design/AGENTS.md ui-geometry row records the T-1017... -> notes.md
