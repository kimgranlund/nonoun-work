---
id: T-1475
issue: 946
title: "design: an explore-variants page says why Copy waits, and shows earlier answers as they were written"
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
A reader who comes back to a changed page can always finish and copy the answers.

## Intent
- Do: repair the three gaps below.
- Non-goals: a new kind of question; a change to the copied JSON.
- Done when: the criteria below hold.

## Context
The check of #857 left three gaps in `plugins/design/skills/explore-variants/assets/feedback.js`. (a) In an ordered question, a held answer in the first place blocks Copy, and the message does not say which option to look at. (b) When an option that was answered is removed and the reader had chosen no next step, the page says nothing about it. (c) Quotes inside a note are shown nested in the text "Earlier answer" and look like the end of the note. The page is checked by `scripts/check-creative-workflow.mjs`; its browser part runs on the Mac of the maintainer.

## Acceptance criteria
- [ ] 1. Copy names the option that it waits for, and the reader reaches it with one key press or click.
- [ ] 2. A removed option with an answer is named once, with its answer, whether a next step was chosen or not. Nothing of it goes into the copied JSON as a present answer.
- [ ] 3. A note with single and double quotes, line breaks and `<b>` is shown exactly as it was written, as text.
- [ ] 4. Each of the three has a case in `scripts/check-creative-workflow.mjs` with a broken copy that turns it red. The report says which cases ran without a browser.
- [ ] 5. `SKILL.md` of the skill stays below 18,000 characters.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/explore-variants/**`, `scripts/check-creative-workflow.mjs`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L2 · verdict: closed by reason (Built by codex in PR #952, checked by nonoun-author at f64cc16dd, merged with c70ee9019. Read in full, the risky parts tried.) · verifier: none · base: none
- Changed: see commits
- Commits: none
