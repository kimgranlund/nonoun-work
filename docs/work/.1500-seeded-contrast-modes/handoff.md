---
id: T-1500
issue: 997
title: "design: ui-colors keeps the contrast modes strong in the stylesheet with seeds"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-30
---

## Goal
Someone who asks for more contrast gets it, also when the page uses the stylesheet where one seed makes the palette.

## Intent
- Do: the contrast modes of `system.seeded.css`.
- Non-goals: a change of the generated file, of the light and dark mode of the seeded file, or of the thresholds.
- Done when: the criteria below hold.

## Context
T-1491 writes the mixed steps in every mode and says in the report what that costs. With the default request, 13 of 57 pairs that pass in the generated `dark-contrast` miss when mixed, the worst 15.0 of 45, and 6 of 57 in `light-contrast`. Build on the branch of T-1491. The table of shares is one for all modes, and the seed is light step 9.

## Acceptance criteria
- [ ] 1. With the default request the contrast modes lose no pair in sRGB and in Display P3 that passes in the generated file. When this cannot be reached for a seed, the report and the command name the pairs.
- [ ] 2. A changed seed still changes the steps of its family in these modes. A browser check in Chromium reads the colours.
- [ ] 3. The report says how the contrast modes are made, for example with a table of their own, and the largest and median distance for them.
- [ ] 4. Light, dark and dim stay the same byte for byte.
- [ ] 5. The sentence in the reference that sends people who need the contrast modes to the generated file is changed to what is true then.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/ui-colors/**`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1500: Read at this commit, no finding. The joined checks of all 20 changes passed: 168 jobs, the design gate and the browser checks of the changed skills. Commit 16c5934a38eca234faceb9a25e4aac8cd51b6c6b is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
