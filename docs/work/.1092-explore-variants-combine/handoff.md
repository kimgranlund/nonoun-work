---
id: T-1092
issue: 253
title: "explore-variants: worked example for a combine request"
type: feature        # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1092-t1092
worktree: ../nonoun-work.worktrees/T-1092-t1092
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`explore-variants` shows how to answer an explicit `combine` request: map each pursued study to a user task, keep shared state once, and compare only the navigation that remains open (#249).

## Context
- Source: issue #249.
- The source issue is a spec written by the maintainer: read it in full with `gh issue view <n>`. Treat its acceptance checks as the intent; the criteria below are what this ticket must show.
- `ui-geometry`, `ui-colors`, `ui-interaction-dev` and `explore-variants` are synced from a MacBook source. A local change must be named in that skill's row of `plugins/design/AGENTS.md` ("differs from source ... keep it on the next sync"), as earlier tickets did.
- Checks for design are in `plugins/design/AGENTS.md`, section Checks.
- Target: `plugins/design/skills/explore-variants/SKILL.md` "Reading the feedback", and a reference under `references/` for the worked example.

## Do
- Add the worked example: five studies (preview, structure, warnings, subset, quick finish) mapped to tasks, one selection, warning set and primary action, quick completion from the first view, two navigation options (labeled tabs, icon rail with accessible names) over identical data.
- State when alternatives still need separate evaluation (a conflicting pair), and that an explicit `build` decision stops exploring.

## Acceptance criteria
- `grep -n -i 'combine' plugins/design/skills/explore-variants/SKILL.md` reaches the worked example.
- The example names the shared state, the two navigation options, the conflicting-pair case and the `build` stop.
- `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` and `python3 scripts/check-packaging.py` pass.
- The `explore-variants` row of `plugins/design/AGENTS.md` names this change.

## Outcome

2026-12-18 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 672055751433
- Changed: see commits
- Commits: b1b58b5 T-1092: explore-variants worked example for a combine request; 61d33de T-1092: record lane T-1092-t1092
- Check: 1 `grep -n -i 'combine'` reaches the worked example: pass
- Check: 2 The example names the shared state, the two navigation options, the conflicting-pair case and the...: pass
- Check: 3 `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` and `python3 scripts/check-packaging.py` ...: pass
- Check: 4 The `explore-variants` row of `plugins/design/AGENTS.md` names this change: pass
- Follow-up: note: scripts/check-design.sh ran 0 checks for this change the... -> notes.md
- Follow-up: note: plugins/design/AGENTS.md explore-variants row ends "keep both on... -> notes.md
