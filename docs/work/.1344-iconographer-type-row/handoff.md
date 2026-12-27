---
id: T-1344
issue: 723
title: "design: ui-iconographer proofs icons beside real type and on a selected surface"
type: feature        # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1343]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: [718, 719, 721]    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-26
claimed_by: nonoun-author 2026-12-27
branch: lane/T-1344-t1344
worktree: ../nonoun-work.wt/T-1344-t1344
---

## Goal
The proof of `ui-iconographer` shows icons at their real size beside real type first, so a reviewer can tell whether the drawing, the space or the type should change.

## Intent
- Do: an optional setting in the drawing catalogue that adds a row with type to the proof, a sample of the selected state, and worked examples.
- Non-goals: live controls, buttons for states or densities; choosing a drawing by size (next ticket); any measurement in a real product.
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/design/ui-iconographer.md`, accepted on 2026-12-26: one offline file without live controls. Read "Where they disagree" 1 and row 2 of "Tickets" first. Sources: #718 part 3 and its criteria 2, 3 and 5, #719 criteria 1 to 3, #721 (the standalone proof with its MIT licence). Today `scripts/proof.mjs` writes static HTML from a catalogue and has no type and no script. `references/proof.md` describes the format.

## Acceptance criteria
- [ ] 1. A catalogue without the new setting gives the same HTML as before, byte for byte, shown for the teaching catalogue with and without `--overlay`, `--size` and `--grid`.
- [ ] 2. With the setting, the proof starts with a row at real CSS size: current, trial and neighbour, each beside the same label and H, O, x and digits. Font family, font file, weight, size, letter spacing and line height come from the catalogue. The row stands before every enlargement and has no guides at first.
- [ ] 3. The page waits for the font. If the font did not load, the page says so where the reader looks, and names the font. Tested in a browser with a good file and a broken one. Without a script the page also shows that the font was not checked.
- [ ] 4. Baseline, x-height, cap height, slot and target can be switched on and off by keyboard and pointer. The lines come from the loaded font and the given sizes, not from fixed numbers.
- [ ] 5. The page shows two drawings in the same slot, and one drawing in two slots. In the second case the SVG is the same, and a test compares it.
- [ ] 6. The page shows the same drawing on a plain selected surface with foreground and surface reversed, labelled as a sample and not a control, in light and dark. It holds no button, no role and no state attribute that pretends to be one.
- [ ] 7. The examples, all from artwork published as paths with a licence or drawn for this skill: an open sign that stays as it is, an object that is filled and keeps its openings, the unchanged sign on the selected surface, a small fitted drawing beside the large one scaled down at the same size (the two differ, and a test says so), and the two letter cases of #721 as trials with their licence, before and after at the same origin, light and dark, with a neighbour, an overlay, the intended correction and one thing that stayed fixed. The small and the large drawing are compared apart, and the text says why the small Lexicon spine may move while the large one stays centred. Sizes include 14 and 16 px.
- [ ] 8. `proof.md` says how to use the setting, that the font is written into the page and its licence decides who may get the file, that 1x and 2x still need a look at the raster, and that a proof does not show that a product uses the drawing.
- [ ] 9. The headless tests are in the skill's row of `scripts/check-design.sh`. The browser test is in `scripts/check-design-browser.sh`, and each rule in it is red for a broken copy.

## Constraints
- One HTML file that loads nothing. The only script waits for the font and places the lines.
- Input is checked as today: no markup from the catalogue reaches the page unescaped, and a font file that is missing or no font stops the build with a message.
- No font file is added to the skill; a test makes or finds its own and says so if it cannot.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/ui-iconographer/scripts/**`, `plugins/design/skills/ui-iconographer/evals/**`, `plugins/design/skills/ui-iconographer/references/proof.md`, `plugins/design/skills/ui-iconographer/references/workflow.md`, `plugins/design/skills/ui-iconographer/references/drawing.md`, `plugins/design/skills/ui-iconographer/references/examples/**`, `plugins/design/skills/ui-iconographer/SKILL.md`, `scripts/check-design.sh`, `scripts/check-design-browser.sh`, `scripts/test-design-browser.sh`
- Shared: `changelog.d/**`, `plugins/design/AGENTS.md`, `scripts/skill-independence.json`

## Outcome

2026-12-27 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L3 (fable) · base: 1de1a71341fd
- Changed: see commits
- Commits: 676a9c8 T-1344: ui-iconographer shows icons beside real type in the proof; 632882a T-1344: record lane T-1344-t1344
- Check: 1 A catalogue without the setting gives the same HTML as before, byte for byte, with and without `-...: pass
- Check: 2 With the setting the proof starts with a row at real CSS size, three drawings each beside the sam...: pass
- Check: 3 The page waits for the font, says where the reader looks when it did not load and names it, teste...: pass
- Check: 4 Baseline, x-height, cap height, slot and target switch on and off by keyboard and pointer; the li...: pass
- Check: 5 Two drawings in the same slot and one drawing in two slots, the SVG the same, and a test compares it: pass
- Check: 6 The same drawing on a plain selected surface, reversed, labelled as a sample and not a control, l...: pass
- Check: 7 The worked examples, with the seven things the criterion lists: pass
- Check: 8 `proof.md` says how to use the setting, that the font is written into the page and its licence de...: pass
- Check: 9 The headless tests are in the skill's row of `scripts/check-design.sh`, the browser test is in `s...: pass
- Deviation: loosened check approved: kim: "Approve it (Recommended)" to "May T-1344 land? Its new browser check goes on the list of checks that the fast check does not run ... This covers both stops of the landing.": scripts/check-design.sh: the `SKIPS` table gains `ui-iconographer/scripts/check-type-specimen.mjs` (line 108), so the audit at line 134 accepts this new browser check without the headless gate running it; `scripts/check-design-browser.sh` runs it, which release CI does not run. No check that ran before stops running.
- Deviation: loosened check approved: kim: "Approve it (Recommended)" to "May T-1344 land? Its new browser check goes on the list of checks that the fast check does not run ... This covers both stops of the landing.": gate files: plugins/design/skills/ui-iconographer/evals/proof.test.mjs, scripts/check-design-browser.sh, scripts/check-design.sh, scripts/test-design-browser.sh: main's own checks refused the change
- Follow-up: decide: plugins/design/skills/ui-iconographer/references/examples/catalogue... -> notes.md
- Follow-up: decide: plugins/design/skills/ui-iconographer/scripts/type-specimen.mjs:114... -> notes.md
- Follow-up: decide: plugins/design/skills/ui-iconographer/scripts/check-type-specimen.m... -> notes.md
- Follow-up: note: plugins/design/skills/ui-iconographer/scripts/check-type-specimen.m... -> notes.md
- Follow-up: note: rule proofs -> notes.md
- Follow-up: note: python3 .../scripts/redck.py deviations <artifacts dir> printed no... -> notes.md
- Follow-up: note: /tmp/icon-examples a copy of a system font, the catalogue and a... -> notes.md
