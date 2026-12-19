---
id: T-1094
issue: 255
title: "ui-geometry: measure nested superellipse corners"
type: spike           # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1094-t1094
worktree: ../nonoun-work.worktrees/T-1094-t1094
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Find out, by measurement, whether nested superellipse corners need a shape-dependent radius adjustment beyond the physical inset, and document an opt-in method only if the data supports one (#247).

## Context
- Source: issue #247. Its 11.3 px candidate is a hypothesis to measure, not a value to ship.
- The source issue is a spec written by the maintainer: read it in full with `gh issue view <n>`. Treat its acceptance checks as the intent; the criteria below are what this ticket must show.
- `ui-geometry`, `ui-colors`, `ui-interaction-dev` and `explore-variants` are synced from a MacBook source. A local change must be named in that skill's row of `plugins/design/AGENTS.md` ("differs from source ... keep it on the next sync"), as earlier tickets did.
- Checks for design are in `plugins/design/AGENTS.md`, section Checks.
- Target: `plugins/design/skills/ui-geometry/references/equations.md` section 5 (curvature). The existing round defaults and the nested-corner rule (T-1017) must not change.

## Do
- Render the 32 px segmented control fixture (1 px border, 2 px padding, 26 px segment) in headless Chrome with `superellipse(1.75)` where supported, and the round fallback (8 px outer, 5 px inner).
- Measure straight-edge and 45° gaps at 1x and 2x for 13 px and the candidate near 11.3 px, with a stated raster tolerance. Keep the script and its output under the ticket records dir.
- If a candidate holds within tolerance, add an opt-in paragraph to section 5 with the derivation or calibration method and its valid range. If none holds, or Chrome lacks the feature, write that result instead and change no default.

## Acceptance criteria
- The result states the measured gaps per candidate at 1x and 2x, the tolerance, and the Chrome version, with the log path.
- Section 5 either gains an opt-in paragraph that names its valid range, or the result says why none was added; the round defaults are unchanged (`git diff $SDLC_BASE_SHA -- plugins/design/skills/ui-geometry/scripts/derive.mjs` shows no change to `inward`).
- `(cd plugins/design/skills/ui-geometry && node --test)` passes.
- `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` passes.

## Outcome

2026-12-18 · lane: solo L3 · verdict: closed by reason (delivered by the solo agent (level L3); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L3 (fable) · base: e713b162399e
- Changed: see commits
- Commits: 77a6a0a T-1094: state the floored R 4 case as the floor draws it (verifier fix-now); ef43e2a T-1094: ui-geometry measured opt-in for nested superellipse corners; 44dad41 T-1094: record lane T-1094-t1094
- Check: 1 The result states the measured gaps per candidate at 1x and 2x, the tolerance, and the Chrome ver...: pass
- Check: 2 Section 5 gains an opt-in paragraph that names its valid range, and the round defaults are unchan...: pass
- Check: 3 `(cd plugins/design/skills/ui-geometry && node --test)` passes: pass
- Check: 4 `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` passes: pass
- Follow-up: fix-now: plugins/design/skills/ui-geometry/references/equations.md:205 the... -> notes.md
- Follow-up: note: plugins/design/skills/ui-geometry/references/equations.md:205 my... -> notes.md
- Follow-up: note: plugins/design/skills/ui-geometry/references/equations.md:205... -> notes.md
- Follow-up: note: .sdlc/runtime/tasks/1094-ui-geometry-superellipse-nesting/measure.l... -> notes.md
- Follow-up: note: .sdlc/runtime/tasks/1094-ui-geometry-superellipse-nesting/measure.m... -> notes.md
