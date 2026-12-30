---
id: T-1491
issue: 978
title: "design: ui-colors writes a stylesheet where one seed makes the whole palette"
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
Someone changes one colour in a stylesheet and gets the whole palette, light and dark, without running the generator again.

## Intent
- Do: points 1 and 5 of issue #882 and its named exception to a rule.
- Non-goals: a new calculation (T-1490 did it), a change of the default output, a change in another repository.
- Done when: the criteria below hold.

## Context
The maintainer wrote #882; its "Done when" is the scope here. Build on the branch of T-1490. The skill says "Generated, not derived": no `color-mix()`, `calc()` or relative colour. That stays true for every default output.

## Acceptance criteria
- [ ] 1. With `seeded: true` one request writes the generated and the seeded file, with the same variable names. Without it nothing changes, byte for byte.
- [ ] 2. Each accent family has a seed, and each step is a mix of the seed and a neutral step from the table of T-1490. Changing a seed changes every step of that family in both schemes. A browser check changes seeds in Chromium and reads the computed colours. The commands for WebKit and Firefox are in the suite, so the maintainer session can run them.
- [ ] 3. The label colour on a solid follows the seed with relative colour syntax. A case with a light, a middle and a dark seed shows that it stays readable, or the report names the seeds where it does not.
- [ ] 4. The rule has one named exception, for this file only, in `SKILL.md` and in the check. A `color-mix()` in any other output still fails, shown by a red case.
- [ ] 5. The report of T-1490 is part of the output, so a poor seed is named when the file is written.
- [ ] 6. A reference says when to choose the seeded file and what it costs.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/ui-colors/**`, `scripts/check-design-browser.sh`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1491: Read at this commit, no finding. The joined checks of all 20 changes passed: 168 jobs, the design gate and the browser checks of the changed skills. The join needed three repairs, made by the factory: the row for `seeded`, the list of browser helpers and the copies in `ui-frameworks`. Commit b7b12b9a5da4bfb35c1c40932cd37249f7cccf4d is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
