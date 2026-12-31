---
id: T-1614
issue: 1231
title: "sdlc: file claims stay known when the worktree folder setting changes"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
Two writers never get the same file because someone changed a setting.

## Intent
- Do: Let `lanes.py` find the claims of open lanes after `worktree_root:` or `lanes_root:` has a new value.
- Non-goals: A move of open worktrees; a change to the legacy folders that are read today; a new setting.
- Done when: the criteria below hold.

## Context
`lane_claims.py` keeps the claims of all lanes in `<lanes root>/claims.json`. If the file is not there it reads the one under a legacy folder (T-1254). It does not look in a folder that the project itself had set before. So a new value of the setting can hide the claims of lanes that are still open, and a second lane can take the same file. This is a reading of the code, so show it first.

## Acceptance criteria
- [ ] 1. A case shows the fault first: a lane with a claim, a new value of the setting, and a second lane that gets the same file.
- [ ] 2. After the repair the second lane is refused, or `lanes.py` stops and names the old file and the command that carries the claims over. The guide says which.
- [ ] 3. A lane that is closed does not come back through an old file.
- [ ] 4. Two processes that do this at the same time lose no claim.
- [ ] 5. The registered worktrees of Git are the source for where open lanes are, not a guess at folder names.

## Constraints
- Files: `plugins/sdlc/scripts/lane_claims.py`, `plugins/sdlc/scripts/wtroot.py`, `plugins/sdlc/scripts/lanes_tests/**`, `plugins/sdlc/references/worktrees.md`
- Shared: `changelog.d/**`, `docs/references/sdlc-internals.md`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1614: Read in full and checked on a Mac together with #1258. Every job of the long check passed, among them the six lanes jobs. Commit 6a27cf0e619d57fe2b0a91d730eb1f5b90774d00 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
