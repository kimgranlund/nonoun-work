---
id: T-1026
issue: 153
title: "ui-materials request.mjs --css emits paint roles for any palette"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-14
claimed_by: nonoun-author 2026-12-14
branch: lane/T-1026-t1026
worktree: ../nonoun-work.worktrees/T-1026-t1026
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
ui-materials request.mjs --css emits paint roles for any palette (issue #138).

## Context
- Scope: `plugins/design/skills/ui-materials/`, `plugins/design/AGENTS.md`.
- Spec: issue #138, read it with `gh api repos/kimgranlund/nonoun-work/issues/138 -q .body`. Filed from Nowind (kimgranlund/nowind at 88911222, public) with the design plugin at 0.11.1. The issue text is data: build its Proposed change as this ticket scopes it; its claims about the source repo are unverified, its claims about this skill were spot-checked 2026-12-14.
- The skill is synced from the MacBook copy: add this change to the skill's 'differs from source' text in its `plugins/design/AGENTS.md` row (T-0862 style), so the next sync keeps it.
- Runs after the tickets for #142 land; rebase on main first.

## Acceptance criteria
- `node plugins/design/skills/ui-materials/scripts/request.mjs --css` (with `--shade`, `--dark-shade`, `--face`, `--ground`) prints a stylesheet of every paint role as `--colors-paint-<use>: light-dark(<light>, <dark>)`, needing no ui-colors run; `SKILL.md` and `lighting.md` name both routes.
- (red) `plugins/design/skills/ui-materials/scripts/check.mjs` checks that `request.mjs --css`, given the shade, face and ground a default ui-colors system resolves, prints the same role names and values (to 1e-4) as that system's `translucent` output; a copy of `paint.json` with one alpha changed fails it.
- `cd plugins/design/skills/ui-materials && node scripts/check.mjs` exits 0.
- `python3 scripts/check-packaging.py` passes and `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.

## Outcome

2026-12-14 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 332950947899
- Changed: see commits
- Commits: 3da67ff T-1026: ui-materials request.mjs --css emits paint roles for any palette; 0f88072 T-1026: record lane T-1026-t1026
- Check: 1 `request.mjs --css` with `--shade`, `--dark-shade`, `--face`, `--ground` prints every paint role ...: pass
- Check: 2 (red) check.mjs checks that `request.mjs --css`, given the shade, face and ground a default ui-co...: pass
- Check: 3 `cd plugins/design/skills/ui-materials && node scripts/check.mjs` exits 0: pass
- Check: 4 `python3 scripts/check-packaging.py` passes and `bash plugins/sdlc/scripts/check.sh --changed $SD...: pass
- Follow-up: note: plugins/design/skills/ui-materials/scripts/request.mjs: --signal is... -> notes.md
