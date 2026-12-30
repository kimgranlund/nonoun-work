---
id: T-1466
issue: 927
title: "design: a type specimen says which drawing it shows and where it works"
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
A designer sees which drawing of an icon stands beside the text, and for which sizes it was made.

## Intent
- Do: add the drawing and its range to the caption, say what the expected bowl is, and give the font message rule its own broken copies.
- Non-goals: new drawings; a change to how a drawing is picked.
- Done when: the criteria below hold.

## Context
In `plugins/design/skills/ui-iconographer`: `scripts/type-specimen.mjs` picks a drawing by size, but its caption names only the ID and the height. `references/drawing.md` judges a curve against "the bowl you expect" and never says what that is; two readers measured the same curve and came to opposite rows of the table. `scripts/check-type-specimen.mjs` proves "the message stands above the row" only by hiding the message, never by moving it. `references/examples/catalogue.json` calls two drawings "accepted" that were made here as examples. Rows 2414, 2378, 2398 and 2396 of `docs/reports/2026-12-30-open-notes-design.md`.

## Acceptance criteria
- [ ] 1. The caption names the drawing and its range of sizes, and says so when the size lies outside every range. It stays readable at 320 px.
- [ ] 2. The guide names the reference curve with a figure or a formula, and two rows that a reader could confuse each have a measured example.
- [ ] 3. A broken copy that moves the message below the row, and one that moves it out of the window, each turn the check red.
- [ ] 4. The catalogue says of each example where it comes from. No example reads as approved work of a real project.
- [ ] 5. The browser check of the skill passes in Chromium, or the report says that it was not run.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/ui-iconographer/**`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L2 · verdict: closed by reason (Built by codex in PR #934, checked by nonoun-author at cad7ecab8, merged with c70ee9019. Read in full, the risky parts tried.) · verifier: none · base: none
- Changed: see commits
- Commits: none
