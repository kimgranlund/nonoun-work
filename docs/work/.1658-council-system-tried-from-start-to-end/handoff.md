---
id: T-1658
issue: 1304
title: "context: council-system is tried from start to end on a small sample"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A reader who follows `council-system` for the first time reaches the result without guessing.

## Intent
- Do: Follow the skill as written, on a council of three seats for a made-up project, with one blind round and one dissent, note every place where the text leaves you to guess or is wrong, and repair these places.
- Non-goals: A new feature; a longer text where a clearer sentence is enough; a change to the description that starts the skill; paid calls.
- Done when: the criteria below hold.

## Context
`council-system` has no test and no recorded trial of its own. `context:council-system` sets the rules for other councils, so a gap repeats in each of them. Work in a temporary folder, with only the text of the skill and no help from this repository.

## Acceptance criteria
- [ ] 1. The pull request lists each place: file and line, what you expected, what happened, and the repair. A place left as it is has a reason.
- [ ] 2. Every command in the skill ran as written, or is marked with the system that it needs.
- [ ] 3. A second run with the repaired text, by a fresh agent or a fresh session, reaches the result. What it still had to guess is listed.
- [ ] 4. What can be checked without a model becomes a small test that is red on the text of today. If nothing can, the pull request says so.
- [ ] 5. `SKILL.md` is not longer than before, or the pull request says what the added lines prevent.

## Constraints
- Files: `plugins/context/skills/council-system/**`
- Shared: `plugins/context/changelog.d/**`

## Outcome

2027-01-01 · lane: full L2 · verdict: closed by reason (T-1658: Read in full and checked on the Mac. Commit 8955c9493a401dc4efa9565d7c605c98b078055c is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
