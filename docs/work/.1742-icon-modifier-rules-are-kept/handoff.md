---
id: T-1742
issue: 1495
title: "ui-iconographer: a badge follows the placement rules that its text names"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-02
---

## Goal
A designer who changes a placement rule sees the drawing change, and a badge never eats into a part that must stay whole.

## Intent
- Do: Make `icon-modifiers.mjs` read the rules it declares or remove them, protect the lines that the cut touches, and test the drawn result instead of its text.
- Non-goals: More kinds of badges than the four; a new drawing of the vehicle; a change to the size selector.
- Done when: the criteria below hold.

## Context
Four faults, found in the review of #1469 and #1470 against #1460. (1) At 32 px from left to right the cut takes about 1.2 units of the line of the windshield. (2) `limit`, `displacement`, `slashAngle` and `paint` stand in the rules and no code reads them. (3) A modifier that a family adds to the rules is refused as unknown, because the check reads the built-in list. (4) The tests compare strings. A white patch in place of a real hole, a wrong gap and a warning dot of 0.01 all pass. Build on #1470, which holds #1469, until both are in main. Put one short entry under "Change list entry" in the pull request when the guidance file of the plugin is outside your files. Name the exact command of a new test in the pull request when its list stands outside your files, and the maintainer adds it when joining.

## Acceptance criteria
- [ ] 1. Changing each of `limit`, `displacement`, `slashAngle` and `paint` changes the result or is refused with its name. No declared rule is unread.
- [ ] 2. A modifier added by a family, with its drawing and priority, is placed. One without a drawing is refused with a clear message.
- [ ] 3. At 16 and 32 px, in both directions, no protected line loses ink, measured on the drawn result.
- [ ] 4. A white patch, a gap that is too small and a dot that is too small each turn a test red.
- [ ] 5. The drawing without a badge stays identical to the last byte.
- [ ] 6. Each new test is red on the text or code of today, and the pull request shows that run.
- [ ] 7. `node --test evals/proof.test.mjs` and the other checks of the skill pass, and the approved drawings keep their hashes.

## Constraints
- Files: `plugins/design/skills/ui-iconographer/scripts/icon-modifiers.mjs`, `plugins/design/skills/ui-iconographer/references/pickup.md`, `plugins/design/skills/ui-iconographer/references/icon-rules.md`, `plugins/design/skills/ui-iconographer/evals/**`
- Shared: `plugins/design/changelog.d/**`

## Outcome

2027-01-02 · lane: full L3 · verdict: closed by reason (T-1742: Pickup badges keep the windshield whole, and unsupported placement settings name the rule to change. Commit 8e8225876d04159b889747fe0b305a24ffc95cb0 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
