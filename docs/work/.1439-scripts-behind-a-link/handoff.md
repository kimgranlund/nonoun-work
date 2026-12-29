---
id: T-1439
issue: 877
title: "design: every command of the design skills also runs through a linked folder"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
A command of a design skill does its work, or stops with a message, when the skill folder is a link.

## Intent
- Do: repair the comparison that decides whether a script was started as a command, and add one check for all of them.
- Non-goals: a change to what a command does; a shared module that one skill would load from another.
- Done when: the criteria below hold.

## Context
Some hosts install a skill as a link. A script that compares `process.argv[1]` with its own address without resolving the link then does nothing and exits 0. T-1421 (#860) repaired `conditions.mjs` and `neighbours.mjs`, and its report lists the remaining places: eight in `ui-geometry`, and scripts in `brand-system`, `component-variants`, `ui-frameworks`, `ui-iconographer`, `ui-interaction-dev`, `ui-materials`, `ui-showcase-bento` and `wireframe-review`.

## Acceptance criteria
- [ ] 1. Each listed script gives the same output and exit code through a linked folder as directly. A script that needs a browser is tried with an input that it refuses.
- [ ] 2. A check that the design gate runs finds each script with the old comparison and names it. It is red when one repaired script is put back.
- [ ] 3. Importing a script still starts nothing. One case for each skill that is imported by another file.
- [ ] 4. Generated copies are made by their own command and not edited by hand.

## Constraints
- Start from fresh `main`, after #860 is merged.
- `brand-system` is changed in #857 too. Leave that skill out and name it in the report.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/*/scripts/**`, `scripts/check-design.sh`
- Shared: `plugins/design/changelog.d/**`

## Outcome

2026-12-29 · lane: full L2 · verdict: closed by reason (Built by codex in PR #886, checked by nonoun-author at 398d444bb, merged with 9b53d8808. All 27 commands run through a linked folder here, and all 49 design checks pass. The only command left with the old comparison is brand-system.mjs, which stays with #857 as agreed.) · verifier: none · base: none
- Changed: see commits
- Commits: none
