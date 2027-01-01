---
id: T-1655
issue: 1301
title: "dev-tools: git-bare-repo-setup is tried from start to end on a small sample"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A reader who follows `git-bare-repo-setup` for the first time reaches the result without guessing.

## Intent
- Do: Follow the skill as written, on a repository that you make: a new set-up, a move of an ordinary clone with two branches and uncommitted work, and the way back, note every place where the text leaves you to guess or is wrong, and repair these places.
- Non-goals: A new feature; a longer text where a clearer sentence is enough; a change to the description that starts the skill; paid calls.
- Done when: the criteria below hold.

## Context
`git-bare-repo-setup` has no test and no recorded trial of its own. It is mostly commands, and a wrong one can lose work. Work in a temporary folder, with only the text of the skill and no help from this repository.

## Acceptance criteria
- [ ] 1. The pull request lists each place: file and line, what you expected, what happened, and the repair. A place left as it is has a reason.
- [ ] 2. Every command in the skill ran as written, or is marked with the system that it needs.
- [ ] 3. A second run with the repaired text, by a fresh agent or a fresh session, reaches the result. What it still had to guess is listed.
- [ ] 4. What can be checked without a model becomes a small test that is red on the text of today. If nothing can, the pull request says so.
- [ ] 5. `SKILL.md` is not longer than before, or the pull request says what the added lines prevent.

## Constraints
- Files: `plugins/dev-tools/skills/git-bare-repo-setup/**`
- Shared: `changelog.d/**`

## Outcome

2027-01-01 · lane: full L2 · verdict: closed by reason (T-1655: Read in full. Its test runs every command of the guide and passes on the Mac too. Commit 908c46c2a3a0cd8ee87820e56e6befc5f5053e53 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
