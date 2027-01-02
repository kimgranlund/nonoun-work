---
id: T-1766
issue: 1542
title: "design: the CSS contract of ui-frameworks states one rule for lengths, and its old checks are marked as history"
type: bug             # feature | bug | chore | spike | idea
status: ready     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-02
---

## Goal
A reader of the ui-frameworks documents knows which lengths may be calculated, and every command in them exists.

## Intent
- Do: State for which kind of kit a length must be a plain number and for which it may be calculated. Separate the commands that a reader can run today from the record of earlier checks.
- Non-goals: A change of a program; a change of who decides lengths (ui-geometry); deleting the record of earlier results.
- Done when: the criteria below hold.

## Context
The review of T-1749 (#1502, report in #1539) found that `docs/specs/css-contract.md` asks for literal lengths near line 41 and describes live calculations near line 266, while a linked kit with a calculated gap passes `tokens.mjs --check`. `docs/checks.md` from about line 364 and `docs/specs/foundation.md` from about line 279 name programs that the plugin does not contain. Put one short entry under "Change list entry" in the pull request when the guidance file of the plugin is outside your files. Name the exact command of a new test in the pull request when its list stands outside your files, and the maintainer adds it when joining.

## Acceptance criteria
- [ ] 1. Two readers with a fixed and with a linked kit reach the same verdict from the document as `tokens.mjs --check` does. The PR shows both.
- [ ] 2. Every command in the three documents runs as written, or stands in a part that is marked as history with its date.
- [ ] 3. A small test lists the local programs that the three documents name for use today and fails when one is missing. It is red on the text of today.

## Constraints
- Files: `plugins/design/skills/ui-frameworks/docs/**`, `plugins/design/skills/ui-frameworks/tests/**`
- Shared: `plugins/design/changelog.d/**`
