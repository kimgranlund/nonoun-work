---
id: T-1741
issue: 1494
title: "ui-iconographer: the smallest gap between two parts is measured in an authored icon"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-02
---

## Goal
A rule about the smallest gap is either kept or reported as broken, and never stays open without a word.

## Intent
- Do: Give each icon that `author.mjs` makes the places where its gaps are measured, and judge the rule `minGap` by them. Then repair the example or its rule.
- Non-goals: A new rule; a change to how `icon-geometry.mjs` measures; a lower limit only to make the example pass without a reason.
- Done when: the criteria below hold.

## Context
`author.mjs` names no places for measuring a gap, so the result for `minGap` is "pending". The example `references/examples/field-reply.json` asks for a gap of 1. Measured by hand its gap is between 0.81 and 0.85. So the example that a reader copies breaks its own rule and nothing says so. Found in the review of #1469 and #1470 for #1464. Build on #1470, which holds #1469, until both are in main. Put one short entry under "Change list entry" in the pull request when the guidance file of the plugin is outside your files. Name the exact command of a new test in the pull request when its list stands outside your files, and the maintainer adds it when joining.

## Acceptance criteria
- [ ] 1. The example reply reports a measured smallest gap at each of its sizes, and no row for `minGap` says "pending".
- [ ] 2. A planted reply whose gap is below the limit is reported as broken, with the two parts and the measured number.
- [ ] 3. An icon without a gap to measure says so in words, and does not pass as kept.
- [ ] 4. The example keeps its own rule, or the pull request says why the limit changed.
- [ ] 5. Each new test is red on the text or code of today, and the pull request shows that run.
- [ ] 6. `node --test evals/proof.test.mjs` and the other checks of the skill pass, and the approved drawings keep their hashes.

## Constraints
- Files: `plugins/design/skills/ui-iconographer/scripts/author.mjs`, `plugins/design/skills/ui-iconographer/scripts/icon-exchange.mjs`, `plugins/design/skills/ui-iconographer/references/author.md`, `plugins/design/skills/ui-iconographer/references/examples/**`, `plugins/design/skills/ui-iconographer/evals/**`
- Shared: `plugins/design/changelog.d/**`

## Outcome

2027-01-02 · lane: full L2 · verdict: closed by reason (T-1741: Authoring measures the smallest declared gap at each size and flags a broken or unmeasurable limit. Commit b9c399cc73e8150c1bcd686dfd05f87e91b81e94 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
