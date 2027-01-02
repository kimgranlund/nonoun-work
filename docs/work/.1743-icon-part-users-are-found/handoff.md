---
id: T-1743
issue: 1496
title: "ui-iconographer: every icon that uses a shared part is found, not listed by hand"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-02
---

## Goal
Before a shared wheel changes, a designer sees every icon that it touches.

## Intent
- Do: Work out the affected icons from the records of the icons themselves, and add the bicycle.
- Non-goals: A database; a change to how parts are drawn; taking over a new revision without a yes.
- Done when: the criteria below hold.

## Context
#1458 asks for a wheel shared by pickup, bicycle and bus, and for a list of the icons that a change touches. In `scripts/icon-parts.mjs` the list is written by hand as pickup, bus and van (about line 94), and the bicycle is missing. A fourth user of the wheel would stay unseen. Build on #1470, which holds #1469, until both are in main. Put one short entry under "Change list entry" in the pull request when the guidance file of the plugin is outside your files. Name the exact command of a new test in the pull request when its list stands outside your files, and the maintainer adds it when joining.

## Acceptance criteria
- [ ] 1. The list comes from the records. An icon that is added and uses the wheel appears in it without a change to the code.
- [ ] 2. Pickup, bicycle and bus each appear once, also when one uses the wheel twice or through another part.
- [ ] 3. A copy that was detached does not appear, and a pinned older revision keeps its drawing.
- [ ] 4. A cycle and a missing revision are refused with the name of the part.
- [ ] 5. Each new test is red on the text or code of today, and the pull request shows that run.
- [ ] 6. `node --test evals/proof.test.mjs` and the other checks of the skill pass, and the approved drawings keep their hashes.

## Constraints
- Files: `plugins/design/skills/ui-iconographer/scripts/icon-parts.mjs`, `plugins/design/skills/ui-iconographer/references/family.md`, `plugins/design/skills/ui-iconographer/evals/**`
- Shared: `plugins/design/changelog.d/**`

## Outcome

2027-01-02 · lane: full L2 · verdict: closed by reason (T-1743: The wheel preview finds every user of a shared part from the drawing records. Commit dc65ac0efdc620d6ebda17200cd581b45267ece1 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
