---
id: T-1490
issue: 977
title: "design: ui-colors finds the mix that comes closest to its own palettes"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: [882]    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
One table of shares, found by calculation, turns any seed into a palette close to the generated one, and a report says how close.

## Intent
- Do: points 2, 3 and 4 of issue #882: the calculation and its report.
- Non-goals: the stylesheet itself and the exception to the rule "Generated, not derived" (the next ticket does that), a table fitted by hand.
- Done when: the criteria below hold.

## Context
The maintainer wrote #882. Nowind will use one seed per palette and mix the other steps in the browser. `ui-colors` writes only finished colours today. Take this ticket after T-1489, both change `ui-colors`. The mix is `color-mix(in oklab, seed <share>, neutral step)`; the calculation must give the same colour as a browser.

## Acceptance criteria
- [ ] 1. A script finds one table for all accent families, light and dark: for each step the share and the neutral step that come closest to the generated ramps. Step 9 is the seed. The same input gives the same table.
- [ ] 2. Chroma on steps 1 to 8 is damped as in the generated ramps. The report compares the found table with the two examples in #882 (step 3 at 25 percent with neutral 1, step 8 at 60 percent with neutral 6) and says why it differs, if it does.
- [ ] 3. The report names per family and mode the largest and the median distance in OKLab, each step out of the order of lightness, and each contrast pair that passes when generated and misses when mixed.
- [ ] 4. A seed that gives a poor ramp is named, with the reason. A very light yellow and a near-grey are cases.
- [ ] 5. The own mix agrees with `color-mix()` of Chromium within a stated distance, for at least 50 pairs that include colours outside sRGB.
- [ ] 6. No default output changes.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/ui-colors/**`, `scripts/check-design-browser.sh`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1490: Read at this commit, no finding. The joined checks of all 20 changes passed: 168 jobs, the design gate and the browser checks of the changed skills. Commit 682329aa63578896b90c14d3263775b4755fff44 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
