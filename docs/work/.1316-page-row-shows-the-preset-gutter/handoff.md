---
id: T-1316
issue: 689
title: "design: the containers table shows the preset's own page gutter"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-24
claimed_by: nonoun-author 2026-12-25
branch: lane/T-1316-t1316
worktree: ../nonoun-work.wt/T-1316-t1316
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
An agent that reads the containers table gets the gutter the grid really uses.

## Context
`node plugins/design/skills/ui-geometry/scripts/derive.mjs --preset affine --n 14 --containers` prints `G = M / 2 = 15px` in the Page row, while the `layout › grid` table of the same preset gives 10 from its own line (seen again on 2026-12-24). Copies of this script or of its output are generated into other places: the inspector panel's geometry runtime and the wireframe-review geometry (T-1021, T-1079).

## Acceptance criteria
- [ ] 1. The Page row prints the gutter of `layout › grid`, with the preset's own line as its reason where it has one, for every preset. A preset without its own line prints what it prints today.
- [ ] 2. A test compares the Page row with the grid table for every preset at n 10, 14 and 22, and fails on the base for affine.
- [ ] 3. Every generated copy is rebuilt with its own command, and its check passes. The report lists the copies it found and how.
- [ ] 4. No other row changes: the report shows the output before and after for every preset.

## Constraints
- Starts after release 1.0.88 (maintainer decision 2026-12-24).
- No GitHub writes, no CI, no paid calls, no installs.
- Files: `plugins/design/skills/ui-geometry/**`, `plugins/design/skills/ui-kit-inspector/**`, `plugins/design/skills/wireframe-review/**`, and the generated copies of `derive.mjs` that `peer-copies.mjs` writes: `plugins/design/skills/component-variants/scripts/derive.mjs`, `plugins/design/skills/ui-materials/scripts/derive.mjs`, `plugins/design/skills/ui-frameworks/scripts/peers/ui-geometry/scripts/derive.mjs`
- Shared: `plugins/design/changelog.d/**`

## Outcome

2026-12-25 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 0e65e6621fb6
- Changed: see commits
- Commits: 7483388 T-1316: design: the containers table shows the preset's own page gutter; 668634e T-1316: handoff: the generated copies are in scope; c63900f T-1316: record lane T-1316-t1316
- Check: 1 The Page row prints the gutter of `layout › grid`, by the preset's own line where it has one; a p...: pass
- Check: 2 A test compares the Page row with the grid table for every preset at n 10, 14 and 22, and fails o...: pass
- Check: 3 Every generated copy is rebuilt and its check passes; the report lists the copies and how: pass
- Check: 4 No other row changes; the report shows the output before and after for every preset: pass
- Follow-up: decide: plugins/design/skills/ui-geometry/scripts/derive.mjs:822 for... -> notes.md
