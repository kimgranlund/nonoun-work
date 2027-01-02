---
id: T-1753
issue: 1506
title: "journey: one sentence becomes a brand, a design system and a page"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-02
---

## Goal
Someone with one sentence reaches a page that still follows the idea of its brand.

## Intent
- Do: Start with one sentence about a made-up repair shop. Go through make-brand, brand-expression, ui-colors, ui-geometry, ui-design-system and ui-content to one page, and write down each handover.
- Non-goals: A new guide; a finished brand; paid calls.
- Done when: the criteria below hold.

## Context
The guides were tried one at a time. Here the question is whether the result of one is what the next one needs. Use programs in place of agents, so that it costs nothing. Work in a temporary folder. #1465 to #1468 give the brand side its foundation. Build on their pull requests until they are in main. Put one short entry under "Change list entry" in the pull request when the guidance file of the plugin is outside your files. Name the exact command of a new test in the pull request when its list stands outside your files, and the maintainer adds it when joining.

## Acceptance criteria
- [ ] 1. The pull request lists each handover from one guide to the next: what was handed on, what was missing, and what you had to guess.
- [ ] 2. Nothing was asked twice, and no decision of an earlier step got lost or was changed without a word.
- [ ] 3. Small faults in the named files are repaired. Larger ones are described, and the maintainer files them.
- [ ] 4. A second run by a fresh session reaches the end. What it still had to guess is listed.
- [ ] 5. No `SKILL.md` is longer than before, or the pull request says what the added lines prevent.
- [ ] 6. Two choices on the page, one in words and one in form, are traced back to the idea of the brand.

## Constraints
- Files: `plugins/brand-design/skills/make-brand/**`, `plugins/brand-design/skills/brand-expression/**`, `plugins/design/skills/ui-design-system/**`, `plugins/design/skills/ui-colors/SKILL.md`, `plugins/design/skills/ui-geometry/SKILL.md`, `plugins/design/skills/ui-content/SKILL.md`
- Shared: `changelog.d/**`, `plugins/design/changelog.d/**`

## Outcome

2027-01-02 · lane: full L3 · verdict: closed by reason (T-1753: The design system guide carries earlier answers and brand decisions through to the page. Commit 9108d36f520dd0d0e4374a614f08b59f06424132 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
