---
id: T-1598
issue: 1199
title: "repository: four full skill guides get room again"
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
- Do: Move one part that only some readers need from each of four guides into its `references/` folder.
- Non-goals: A change of any rule; shorter wording for its own sake; a change to a description; the other guides.
- Done when: the criteria below hold.

## Context
A guide may hold 18,000 characters. `code-projects/instructions` has 17,789 bytes, `dev-tools/app-as-cli` 17,710, `design/ui-materials` 17,698 and `design/component-variants` 17,565. Each small addition now needs a search for words to take out, and that has already cost rules their clarity.

## Acceptance criteria
- [ ] 1. Each of the four guides is below 16,500 characters.
- [ ] 2. The part that moves is needed by one route only. The guide keeps one line that says when to read it.
- [ ] 3. A table in the pull request shows each rule that moved with its old and its new place. No rule is lost or reworded, except for a link.
- [ ] 4. `python3 scripts/check-packaging.py` and the checks of the four skills pass, and no link breaks.
- [ ] 5. A fresh reader with one task per skill that needs the moved part finds it. The report says what was asked and what the reader opened.

## Constraints
- Files: `plugins/code-projects/skills/instructions/**`, `plugins/dev-tools/skills/app-as-cli/**`, `plugins/design/skills/ui-materials/**`, `plugins/design/skills/component-variants/**`
- Shared: `changelog.d/**`, `plugins/design/changelog.d/**`, `plugins/code-projects/changelog.d/**`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1598: Joined with a first level heading in the moved file. Green in 178 jobs and 27 design checks. Commit 45ebe5ef218775a1cd492b5b696b21af8b3e8c23 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
