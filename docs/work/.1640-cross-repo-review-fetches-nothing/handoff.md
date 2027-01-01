---
id: T-1640
issue: 1286
title: "context: cross-repo-review fetches nothing, also with an older Git"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A review never downloads objects that the local copy does not have.

## Intent
- Do: Find a guard that Git 2.34 obeys too, or refuse with a clear line when the copy is partial and Git is too old.
- Non-goals: A change to what the review compares; raising the lowest Git version of the whole plugin.
- Done when: the criteria below hold.

## Context
You found this during #1278: with Git 2.34.1 `test_missing_objects_are_not_fetched` fails. `GIT_NO_LAZY_FETCH=1 git show HEAD:a` fetched the missing object, while 2.39.5 and 2.47.3 ended with 128.

## Acceptance criteria
- [ ] 1. In a partial clone with one missing object the count of missing objects is the same before and after the review, with Git 2.34.1 and with a new Git.
- [ ] 2. The user reads which copy is incomplete and what to do.
- [ ] 3. A complete clone gives the same result as before, byte for byte.
- [ ] 4. Without the guard the new case is red on both versions or on the old one, and the pull request says which.

## Constraints
- Files: `plugins/context/skills/cross-repo-review/**`
- Shared: `plugins/context/changelog.d/**`

## Outcome

2027-01-01 · lane: full L1 · verdict: closed by reason (T-1640: Read in full and checked on the Mac with eleven other pull requests. Commit d6e4b2d36f83779fca499728ceb47d4e422deba1 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
