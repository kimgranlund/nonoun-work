---
id: T-1609
issue: 1218
title: "repository: room again in the onboard and brand council guides"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
The next sentence in these guides does not stop a landing.

## Intent
- Do: Move one part that only some readers need from each of these guides into its `references/` folder, as in T-1598.
- Non-goals: A change of any rule; shorter wording for its own sake; a change to a description; the other guides.
- Done when: the criteria below hold.

## Context
A guide may hold 18,000 characters. `sdlc/onboard` has 17,439 and `brand-design/check-brand-council` 17,396. T-1598 (#1199, pull request #1205) did the same for four other guides. A moved file starts with a heading of the first level.

## Acceptance criteria
- [ ] 1. Each of these guides is below 16,500 characters.
- [ ] 2. The part that moves is needed by one route only. The guide keeps one line that says when to read it.
- [ ] 3. A table in the pull request shows each rule that moved with its old and its new place. No rule is lost or reworded, except for a link.
- [ ] 4. `python3 scripts/check-packaging.py` and the checks of these skills pass, and no link breaks.
- [ ] 5. A fresh reader with one task per skill that needs the moved part finds it. The report says what was asked and what the reader opened.

## Constraints
- Files: `plugins/sdlc/skills/onboard/**`, `plugins/brand-design/skills/check-brand-council/**`
- Shared: `changelog.d/**`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1609: Read in full. Both guides are below the size limit and every moved link resolves. Commit b9295dca6d2ceab161a53875499aeecc538bff21 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
