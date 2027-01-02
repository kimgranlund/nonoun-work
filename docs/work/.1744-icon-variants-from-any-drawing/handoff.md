---
id: T-1744
issue: 1497
title: "ui-iconographer: a blend between two drawings works for more than the built-in square"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-02
---

## Goal
A family can ask for a weight between two of its own drawings and gets a drawing or a clear no.

## Intent
- Do: Let `icon-axes.mjs` take the two drawings from the record of the family, and compare them point by point before it blends.
- Non-goals: Adding or removing a point to make two drawings fit; a font format; motion.
- Done when: the criteria below hold.

## Context
#1462 asks for a check of two drawings before a blend. In `scripts/icon-axes.mjs` (about lines 88 to 92) both drawings must equal a square frame that the code itself builds, so no drawing of a family can pass. Build on #1470, which holds #1469, until both are in main. Put one short entry under "Change list entry" in the pull request when the guidance file of the plugin is outside your files. Name the exact command of a new test in the pull request when its list stands outside your files, and the maintainer adds it when joining.

## Acceptance criteria
- [ ] 1. Two compatible drawings that are not squares, at least one of them with a curve, blend at the ends, the quarters and the middle.
- [ ] 2. A different number of outlines or points, another start point, another direction and another kind of point are each refused with their reason, and never repaired in silence.
- [ ] 3. A pickup that loses its window at small sizes gives the named small drawing, and the text says why.
- [ ] 4. A lost inner opening at a weight in the middle is refused, although both ends are good.
- [ ] 5. Each new test is red on the text or code of today, and the pull request shows that run.
- [ ] 6. `node --test evals/proof.test.mjs` and the other checks of the skill pass, and the approved drawings keep their hashes.

## Constraints
- Files: `plugins/design/skills/ui-iconographer/scripts/icon-axes.mjs`, `plugins/design/skills/ui-iconographer/references/icon-axes.md`, `plugins/design/skills/ui-iconographer/evals/**`
- Shared: `plugins/design/changelog.d/**`

## Outcome

2027-01-02 · lane: full L3 · verdict: closed by reason (T-1744: Matching family drawings blend, curves included, and a refused blend says why. Commit 3c4378117f697c16cf4cfb1a6e4a0e9a8388ee41 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
