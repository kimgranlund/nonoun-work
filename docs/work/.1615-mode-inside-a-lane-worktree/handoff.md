---
id: T-1615
issue: 1232
title: "sdlc: switching the mode inside a lane changes the right files or says why not"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A person who switches the mode in the wrong folder is told, and nothing half changed is left.

## Intent
- Do: Try `onboard.py mode` and `onboard.py start` in a lane worktree, a plain linked worktree and a bare set-up, and repair what goes wrong.
- Non-goals: New modes; a change to what the commands do in the main checkout.
- Done when: the criteria below hold.

## Context
T-1400 built one command for the mode. It was tried in main checkouts only. The settings block and `.claude/settings.json` are in Git, so a switch in a lane stays on that branch, and the session in the main checkout does not see it.

## Acceptance criteria
- [ ] 1. A table in the pull request: for each of the three places, the command, what it wrote, and what a session there and in the main checkout sees afterwards.
- [ ] 2. In a lane worktree the command changes nothing and names the main checkout and the command to run there. If you find a better answer, the pull request says why.
- [ ] 3. An interrupted run leaves either the old or the new state.
- [ ] 4. A case for each place is red without the rule.

## Constraints
- Files: `plugins/sdlc/scripts/onboard.py`, `plugins/sdlc/skills/onboard/**`
- Shared: `changelog.d/**`, `docs/references/sdlc-internals.md`

## Outcome

2026-12-31 · lane: full L1 · verdict: closed by reason (T-1615: Read in full, with the repair for bare repositories, and green in the long check of the joined batch. Commit 116e75e9047a648054efcb5b7de716d4d6d3e855 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
