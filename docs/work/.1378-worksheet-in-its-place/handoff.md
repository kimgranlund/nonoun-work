---
id: T-1378
issue: 758
title: "design: fill-worksheet shows a value where it will appear"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: [T-1377]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-27
branch: lane/T-1378-t1378
worktree: ../nonoun-work.wt/T-1378-t1378
---

## Goal
Fill-worksheet shows a value where it will appear.

## Intent
- Do: a live preview per field, choices for fields with allowed values, and a way to the next open field.
- Non-goals: drawing the project's real page inside the worksheet; several people.
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/skill-improvements.md`, accepted on 2026-12-27. Source: #732. Wanted first by 6 of 10. A value was often right by itself and wrong in its place, for example a heading cut off in a card of 160 px. The maintainer also approved offering the allowed values: today `enum` only refuses a wrong one.

## Acceptance criteria
- [ ] 1. A field can name one or more places: a label, a width, the number of lines and a template of the project in plain HTML and CSS without scripts. All places change while the person types, chooses or approves.
- [ ] 2. Without a template, a plain frame at the right width shows whether the text fits. Text that is cut off is named in words, not only by the picture.
- [ ] 3. A project template cannot run scripts, load anything or change the worksheet around it. A test tries each.
- [ ] 4. A field with allowed values offers them as choices by pointer and keyboard. The project's suggestion is not chosen in advance.
- [ ] 5. "Next unanswered" moves to the next open field and says how many are left.
- [ ] 6. A worksheet without the new entries gives the same page as before, apart from the "Next unanswered" button.
- [ ] 7. The demo shows one value in two places, one of them cut off. It was looked at once at 390 px and in both themes.

## Constraints
- The skill works beside what a project already has: it reads the project's own list or check where there is one, and it says what it did not look at.
- The gate runs `node --test scripts/reconcile.test.mjs` for this skill: new cases go there or are imported there. Leave the parts between the `page-kit` marks unchanged.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/fill-worksheet/**`
- Shared: `changelog.d/**`, `plugins/design/AGENTS.md`

## Outcome

2026-12-27 · lane: solo L3 · verdict: closed by reason (delivered by the solo agent (level L3); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L3 (fable) · base: 854cc8ba5d70
- Changed: see commits
- Commits: da9fd33 T-1378: a template without a place for the text is named and never stops an answer from being saved; b477efa T-1378: fill-worksheet shows a value in the places where it will appear, offers allowed values, and goes to the next open field; 25ab687 T-1378: record lane T-1378-t1378
- Check: 1 A field can name one or more places (a label, a width, the number of lines, a template in plain H...: pass
- Check: 2 Without a template a plain frame at the right width shows whether the text fits; cut text is name...: pass
- Check: 3 A project template cannot run scripts, load anything or change the worksheet around it; a test tr...: pass
- Check: 4 A field with allowed values offers them as choices by pointer and keyboard; the project's suggest...: pass
- Check: 5 "Next unanswered" moves to the next open field and says how many are left: pass
- Check: 6 A worksheet without the new entries gives the same page as before, apart from the "Next unanswere...: pass
- Check: 7 The demo shows one value in two places, one of them cut off; looked at once at 390 px and in both...: pass
- Follow-up: fix-now: plugins/design/skills/fill-worksheet/assets/places.js:84 a template... -> notes.md
- Follow-up: decide: plugins/design/skills/fill-worksheet/references/places.md:20 says... -> notes.md
- Follow-up: decide: plugins/design/skills/fill-worksheet/assets/worksheet.css:81 from... -> notes.md
- Follow-up: decide: docs/work/1378-worksheet-in-its-place/handoff.md criteria 4 and 6... -> notes.md
- Follow-up: note: plugins/design/skills/fill-worksheet/assets/demo.worksheet.json the... -> notes.md
- Follow-up: note: both defects of the first verdict are repaired -> notes.md
- Follow-up: note: rule proofs, each removed alone in the throwaway worktree and seen... -> notes.md
- Follow-up: note: plugins/design/skills/fill-worksheet/scripts/check.mjs the control... -> notes.md
- Follow-up: note: bash plugins/sdlc/scripts/check.sh --changed... -> notes.md
- Follow-up: note: not run by me: Firefox -> notes.md
