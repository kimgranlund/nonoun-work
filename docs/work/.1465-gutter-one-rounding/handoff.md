---
id: T-1465
issue: 926
title: "design: two reports of ui-geometry give the same gutter"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
A reader gets one gutter for one set of inputs, whichever report they print.

## Intent
- Do: round the gutter once, and name the preset in the source of the bento sample.
- Non-goals: a change to the chosen steps or to a preset that names its gutter.
- Done when: the criteria below hold.

## Context
`derive.mjs --n 14 --preset ladder --containers` prints a page gutter of 12px, and the same call with `--json` gives `layout.grid.g` 11.25px. The default preset does it too: 8px against 7.5px at n 12. An earlier check counted 22 of 58 default cases. `ui-showcase-bento/sources/ui-geometry.json` says that its numbers are those of the preset `standard`, but its command names no preset, so it gives those of the default. Rows 2269 and 514 of `docs/reports/2026-12-30-open-notes-design.md`.

## Acceptance criteria
- [ ] 1. For every preset, unit and size that the skill offers, both reports give the same gutter. The report says how many cases differed before and which value was kept, with the reason.
- [ ] 2. The kept value fits the grid rule of the guide. Where an old number stands in a guide or a sample, it is corrected.
- [ ] 3. The command in the bento source gives exactly the numbers that stand beside it. A check runs it and is red with the command of today.
- [ ] 4. The copies of `derive.mjs` in other skills are generated again and their check passes.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/ui-geometry/**`, `plugins/design/skills/ui-showcase-bento/**`, `plugins/design/skills/ui-frameworks/scripts/peers/**`, `plugins/design/skills/wireframe-review/**`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L2 · verdict: closed by reason (Built by codex in PR #932, checked by nonoun-author at 1996dfd0f, merged with c70ee9019. Read in full, the risky parts tried.) · verifier: none · base: none
- Changed: see commits
- Commits: none
