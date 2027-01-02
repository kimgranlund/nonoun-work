---
id: T-1746
issue: 1499
title: "ui-iconographer: one map leads from a sketch to a released family"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-02
---

## Goal
A reader who starts at the sketch finds the record, the guide and the command of every later step.

## Intent
- Do: Write the map of the records that #1464 asks for, link the guides that nothing links, and settle the two forms of a reply.
- Non-goals: A new format; longer guides; a change to a record that an approved family uses.
- Done when: the criteria below hold.

## Context
`references/proof.md`, `registry.md` and `grid-and-size.md` do not lead to the guides for measuring, drift, release and variants. The map of the records is missing. A reply has two forms, and the name of the family decides which one is read. Found in the review of #1469 and #1470 for #1464. Build on #1470, which holds #1469, until both are in main. Put one short entry under "Change list entry" in the pull request when the guidance file of the plugin is outside your files. Name the exact command of a new test in the pull request when its list stands outside your files, and the maintainer adds it when joining.

## Acceptance criteria
- [ ] 1. One table names each record of #1464, its file, the script that reads it and the guide that explains it. A test fails when a named file or script does not exist.
- [ ] 2. From `SKILL.md` every guide of the skill is reached in at most two links.
- [ ] 3. The form of a reply is stated in the reply itself and not guessed from the name of a family. Old replies are still read, or refused with the way to change them.
- [ ] 4. A fresh reader goes from a sketch to a released icon with the map alone. What was guessed is listed.
- [ ] 5. `SKILL.md` is not longer than before, or the pull request says what the added lines prevent.

## Constraints
- Files: `plugins/design/skills/ui-iconographer/SKILL.md`, `plugins/design/skills/ui-iconographer/references/**`, `plugins/design/skills/ui-iconographer/scripts/icon-exchange.mjs`, `plugins/design/skills/ui-iconographer/scripts/pickup-exchange.mjs`, `plugins/design/skills/ui-iconographer/evals/**`
- Shared: `plugins/design/changelog.d/**`

## Outcome

2027-01-02 · lane: full L2 · verdict: closed by reason (T-1746: One record map leads from a sketch to the release preview, and replies name their format. Commit 56e55f7a50e1173a37cae62d0731ba3d55ed64b6 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
