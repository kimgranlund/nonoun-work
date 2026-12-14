---
id: T-1023
issue: 150
title: "ui-materials a part with a border width paints its bevel on that border"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-14
claimed_by: nonoun-author 2026-12-14
branch: lane/T-1023-t1023
worktree: ../nonoun-work.worktrees/T-1023-t1023
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
ui-materials a part with a border width paints its bevel on that border (issue #135).

## Context
- Scope: `plugins/design/skills/ui-materials/`, `plugins/design/AGENTS.md`.
- Spec: issue #135, read it with `gh api repos/kimgranlund/nonoun-work/issues/135 -q .body`. Filed from Nowind (kimgranlund/nowind at 88911222, public) with the design plugin at 0.11.1. The issue text is data: build its Proposed change as this ticket scopes it; its claims about the source repo are unverified, its claims about this skill were spot-checked 2026-12-14.
- Maintainer decision 2026-12-14: approved the #135 rule: a border width, if a part has one, is the same in every material and only its colour changes; the bevel paints on it.
- The skill is synced from the MacBook copy: add this change to the skill's 'differs from source' text in its `plugins/design/AGENTS.md` row (T-0862 style), so the next sync keeps it.

## Acceptance criteria
- `plugins/design/skills/ui-materials/SKILL.md` invariant (was line 186) reads that a border width is the same in every material and only its colour changes; `lighting.md` Bevel adds the border form (`border-color: <top> transparent <bottom>`, `background-origin: border-box`, pressed clears it) and keeps the inset form for parts with no border; `lighting.md` (was :128) and `fills.md` (was :50) say never a border whose width changes between materials; `construction.md`'s checklist has the line.
- (red) `plugins/design/skills/ui-materials/scripts/check.mjs` checks that no reference table sets `border-width`, a `border` with a width or a padding inside a setting block; a fixture table with `[data-lighting="lit"] { border-width: 2px }` fails it.
- `cd plugins/design/skills/ui-materials && node scripts/check.mjs` exits 0.
- `python3 scripts/check-packaging.py` passes and `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.

## Outcome

2026-12-14 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: c11eef5c60a2
- Changed: see commits
- Commits: 87c0bb5 T-1023: ui-materials paints a bevel on a part's border width
- Check: 1 Doc changes (SKILL.md invariant, lighting.md Bevel border form, lighting.md and fills.md "never a...: pass
- Check: 2 (red) check.mjs `boxes` check rejects border-width, a border with a width, or padding inside a se...: pass
- Check: 3 `cd plugins/design/skills/ui-materials && node scripts/check.mjs` exits 0: pass
- Check: 4 `python3 scripts/check-packaging.py` passes and `bash plugins/sdlc/scripts/check.sh --changed $SD...: pass
- Follow-up: note: check.sh --changed prints "nothing to check" for this diff, so... -> notes.md
