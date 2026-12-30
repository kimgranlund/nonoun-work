---
id: T-1454
issue: 904
title: "design: the measures of a panel drawing join end to end"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
The check of the panel drawings goes red when a measure stands in the wrong place, also when the sum is still right.

## Intent
- Do: check that the measures of one chain start where the one before ends, from edge to edge; give the zero mark its row in the table of lengths.
- Non-goals: new layouts; a narrow form of the example.
- Done when: the criteria below hold.

## Context
`plugins/design/skills/ui-geometry/scripts/panel-layout.mjs` adds the numbers of a chain and compares the sum with the outer edge. It does not look where each measure begins. A gap measure moved by 50 px stays green, and so does a column moved by 5 px together with its measure, with gaps then drawn 5 and 15 px wide and labelled 10 and 10. Both were seen in the check of T-1357. The zero mark of the gain sliders is 16 px long in `panel-layouts.html`, and no row of the table of lengths holds it, although `instrument-panels.md` asks for one for every length.

## Acceptance criteria
- [ ] 1. The two moves above are faults that name the chain and the place. Each is red without the new rule.
- [ ] 2. A chain that does not begin or end at the outer edge is a fault. So is an overlap of two measures of one chain.
- [ ] 3. The zero mark has a row in the table of lengths with its kind and its reason, and a zero mark of another length is a fault.
- [ ] 4. The shipped page has no fault, and its drawing looks the same as before.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/ui-geometry/scripts/panel-layout.mjs`, `plugins/design/skills/ui-geometry/scripts/panel-layout.test.mjs`, `plugins/design/skills/ui-geometry/references/examples/panel-layouts.html`, `plugins/design/skills/ui-geometry/references/instrument-panels.md`
- Shared: `plugins/design/changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Built by codex in PR #912, checked by nonoun-author at 4a676205d, merged with 1cd7423d6. Read in full. Both moves of the ticket are faults now, and the drawings are the same.) · verifier: none · base: none
- Changed: see commits
- Commits: none
