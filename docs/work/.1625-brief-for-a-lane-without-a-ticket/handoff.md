---
id: T-1625
issue: 1254
title: "sdlc: one command writes the checker brief for a lane without a ticket"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A lane without a ticket that needs an independent check gets one without a hand-written line.

## Intent
- Do: Let `dispatch.py` print the fields and the brief for a checker of such a lane, with the commit it judges.
- Non-goals: A new rule about which lanes need a check; a check for lanes that need none; a result recorded for a ticket that does not exist; a start of the checker.
- Done when: the criteria below hold.

## Context
`plugins/sdlc/references/worktrees.md` says: commit the work, put the line `Review sha: <that commit>` in the brief, then run `lanes.py finish <lane> --no-ticket --verifier-agent-id <id>`. No command writes that line. When it is missing or names another commit, the pass does not count and the checker has to run again. With a ticket, `dispatch.py prepare` already writes it.

## Acceptance criteria
- [ ] 1. `python3 plugins/sdlc/scripts/dispatch.py lane-brief <lane> --goal "<what the change is for>"` prints JSON with the same fields for the Agent call as `prepare` does. The pull request says if another name fits the script better.
- [ ] 2. The brief holds the tree, the base commit, the changed paths that match `hash_bound:`, the goal and `Review sha: <full commit of the lane>`.
- [ ] 3. A case passes the printed brief through the real reader in `lane_landing.py`, which finds that commit. The case is red when the line is missing.
- [ ] 4. It refuses a lane with uncommitted work, a lane with a ticket, an unknown lane and a lane that changes no `hash_bound:` path. Each message names the next step. Each has a case that is red without the rule.
- [ ] 5. It writes nothing in the repository and takes no lock.
- [ ] 6. The guide shows the command in place of the hand-written line. The same words work for a project that uses the plugin.

## Constraints
- Files: `plugins/sdlc/scripts/dispatch.py`
- Shared: `changelog.d/**`, `plugins/sdlc/references/worktrees.md`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1625: Read in full and checked on a Mac together with #1261 and #1262. Every job of the long check passed. Commit 1f48a76098312f65158cd6f81ef4b634d8abc15f is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
