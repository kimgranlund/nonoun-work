---
id: T-1343
issue: 722
title: "design: ui-iconographer decides what to change before drawing, and reviews drawing and type apart"
type: feature        # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: [718, 719, 720, 721]    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-26
claimed_by: nonoun-author 2026-12-26
branch: lane/T-1343-t1343
worktree: ../nonoun-work.wt/T-1343-t1343
---

## Goal
A reader of `ui-iconographer` decides what should change (the drawing, its fill, the state of the control, the slot, the spacing or the type) before drawing anything, and "keep the original" is a full answer.

## Intent
- Do: guidance only, in the pages that are there. One decision step, two review passes, letters inside icons, and the matching fields in the brief and the family record.
- Non-goals: the proof tool and new example artwork (next ticket); choosing a drawing by size (the one after).
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/design/ui-iconographer.md`, accepted on 2026-12-26. Read "What the skill has", "Where they disagree" and row 1 of "Tickets" first. Sources: #718 parts 1 and 2, #719 (the brief), #720 parts 1, 2 and 4, #721 (the two suggested texts). The issues are requests, not finished text: check each statement against the skill before you write it. Much is there already: extend it, and link instead of repeating.

## Acceptance criteria
- [ ] 1. `workflow.md` has a decision step before "Draw and fit". It tells apart the drawing, a filled version, the state of a control, the slot or spacing, and the type beside it, and says what to look at for each. It names three cases: an object with a clear outline can be filled and keeps the openings that identify it; an open sign such as a cross, a menu or a plus stays as it is; a state is shown by the control first, with the same drawing. A thicker line alone is not a filled version. A family that has another rule keeps it.
- [ ] 2. "Keep the original" is a result of that step with a line in the record, not a missing answer. The result is noted per drawing and per size.
- [ ] 3. "Prove the change" has two passes with separate notes, one for the drawing (outline, inner spaces, joins, nearest other meaning) and one for the type (cap height, weight, alignment, spacing, reading distance), then one decision. One reviewer can do both, one after the other; a second agent is optional.
- [ ] 4. The review asks what the symbol means before its name is shown, and which other action it could be taken for, apart from where curve, spacing or weight look uneven. Without people who answered, recognition is written down as open. A geometry test never counts as recognition.
- [ ] 5. `drawing.md` says how to judge a letter inside an icon: its own baseline, the space that holds it, outer margins and inner space apart, the height of the crossbar before the line weight, and whether the change belongs to the small drawing, the large one or both. The table of symptoms has a row for a weak return (keep the ends and the directions, lengthen the handles) beside the row for a lumpy one, and the two say how to tell them apart.
- [ ] 6. `brief.template.md` and `family.template.json` have fields for: what was decided to change, whether a filled version makes sense and why, the one correction made and what stayed fixed, the size and state it holds for, measured numbers apart from what a reviewer saw, and checks in the product that are still open. `family.example.json` still resolves and the tests of the skill pass.
- [ ] 7. "Production checks" in `registry.md` asks for every density the product has, and for the rendered size of the icon and of the text: a larger target can still hold a small label.
- [ ] 8. The size of 20 px from #720 and the numbers of the trials in #721 appear only as examples, if at all.

## Constraints
- British spelling and short sentences, as the skill has them. No table or rule stands in two files.
- `SKILL.md` keeps its routes; its table may point to the new step.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/ui-iconographer/references/workflow.md`, `plugins/design/skills/ui-iconographer/references/drawing.md`, `plugins/design/skills/ui-iconographer/references/registry.md`, `plugins/design/skills/ui-iconographer/references/family.md`, `plugins/design/skills/ui-iconographer/references/brief.template.md`, `plugins/design/skills/ui-iconographer/references/family.template.json`, `plugins/design/skills/ui-iconographer/references/noise-icons/family.example.json`, `plugins/design/skills/ui-iconographer/references/noise-icons/study.md`, `plugins/design/skills/ui-iconographer/evals/proof.test.mjs`, `plugins/design/skills/ui-iconographer/evals/triggers.json`, `plugins/design/skills/ui-iconographer/SKILL.md`
- Shared: `changelog.d/**`, `plugins/design/AGENTS.md`

## Outcome

2026-12-27 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L3 (fable) · base: 4a0baf265108
- Changed: see commits
- Commits: a39ea40 T-1343: ui-iconographer decides what to change before drawing, and reviews drawing and type apart; 9f8e9b6 T-1343: record lane T-1343-t1343
- Check: 1 `workflow.md` has a decision step before "Draw and fit" with five things told apart, three cases,...: pass
- Check: 2 "Keep the original" is a result with a line in the record, noted per drawing and per size: pass
- Check: 3 "Prove the change" has two passes with separate notes, then one decision; one reviewer can do bot...: pass
- Check: 4 The review asks the meaning before the name is shown and which other action it could be taken for...: pass
- Check: 5 `drawing.md` says how to judge a letter inside an icon, and the symptom table has a weak return b...: pass
- Check: 6 `brief.template.md` and `family.template.json` have the six fields; `family.example.json` still r...: pass
- Check: 7 "Production checks" in `registry.md` asks for every density and for the rendered size of icon and...: pass
- Check: 8 The 20 px of #720 and the trial numbers of #721 appear only as examples, if at all: pass
- Follow-up: note: T-1343-t1343:docs/planning/design/ui-iconographer.md:18 the... -> notes.md
- Follow-up: decide: T-1343-t1343:plugins/design/skills/ui-iconographer/references/famil... -> notes.md
- Follow-up: decide: T-1343-t1343:plugins/design/skills/ui-iconographer/references/drawi... -> notes.md
- Follow-up: note: T-1343-t1343:docs/planning/design/ui-iconographer.md:67 "Not known"... -> notes.md
