---
id: T-1357
issue: 736
title: "design: ui-geometry compares layouts of control panels as measured drawings"
type: feature        # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-27
branch: lane/T-1357-t1357
worktree: ../nonoun-work.wt/T-1357-t1357
---

## Goal
Before a control panel, an instrument or an operator dialog is built, a person can compare really different layouts as drawings with measures, and see which one fits the way it is operated.

## Intent
- Do: one new reference `references/instrument-panels.md` in `ui-geometry`, one line in its route table, and one worked example.
- Non-goals: a separate skill; a drawing program; building the panel; approving a layout for the person.
- Done when: the criteria below hold.

## Context
The maintainer has a skill of 43 lines for this (23 December 2026). `ui-geometry` owns lengths, and nothing here says how to compare whole panel layouts before building. As a reference it costs no extra line in the list of skills. The parent puts a copy into the run folder; the builder reads it there.

The method in short: write the main action as verb, object and feedback. List every function once with value, unit, limits, state, priority and the smallest usable area. Give all alternatives the same list. Choose three that differ in principle, for example a display above repeated channels, a ledger with fixed columns, a display between mirrored strips, source to destination, one main dial, or an equal grid. Draw the outer edge, axes and repeated distances first, touch areas before visible marks, with room for the hand, the longest label and the widest number. Then check sums, overlaps, reach, keyboard, touch and a narrow window, and recommend one for a named use.

## Acceptance criteria
- [ ] 1. The reference holds the method in the order: what is operated, alternatives, drawings, checks, recommendation. Each length says whether it comes from a source, is computed or is proposed.
- [ ] 2. It uses the names, sizes and formulas of `ui-geometry` and repeats none with another value. A rule that `ui-geometry` has already is linked, not written again.
- [ ] 3. The worked example shows two layouts of one small panel with the same functions and values, as an SVG or HTML page that loads nothing. A script or test recomputes its sums (outer width equals the parts plus the gaps) and finds touch areas that overlap. It is red with one wrong width and with one overlap.
- [ ] 4. It says plainly what drawings cannot show, and that a recommendation is no approval. The weights of the source for scoring are marked as a starting point or left out.
- [ ] 5. `SKILL.md` leads to the reference from one line in its route table and stays below its size limit. `component-variants` and `explore-variants` are named as the way to compare working versions, optional and without a path.
- [ ] 6. `node --test` in the skill folder, `python3 scripts/check-packaging.py` and `bash scripts/check-design.sh --changed main` pass.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/ui-geometry/SKILL.md`, `plugins/design/skills/ui-geometry/references/instrument-panels.md`, `plugins/design/skills/ui-geometry/references/examples/**`, `plugins/design/skills/ui-geometry/scripts/*panel-layout*`
- Shared: `changelog.d/**`, `plugins/design/AGENTS.md`
