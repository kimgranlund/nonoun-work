---
id: T-1513
issue: 1019
title: "repository: one command shows what is new between the agent sessions"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A session sees in one short output whether there is something to do.

## Intent
- Do: a script `scripts/coordination-look.py` that reads GitHub and prints the news for one side.
- Non-goals: writing on GitHub, a decision about what to do next.
- Done when: the criteria below hold.

## Context
Every 15 minutes each side reads new comments in #824, the issues with its `next:` label, and new pull requests. This has been done by hand with four calls each time, more than 100 times. Most looks find nothing.

## Acceptance criteria
- [ ] 1. `python3 scripts/coordination-look.py --as codex|claude [--since <time>]` prints: new comments of the other side in #824, open issues with `next:` for this side, pull requests with a request for review whose commit has no verdict yet, and issues that wait for the maintainer.
- [ ] 2. Without news it prints one line and exits 0. With news it exits 10.
- [ ] 3. It keeps the time of the last look in a file that git ignores, for each side. `--since` does not change that file. A look that fails does not move the time.
- [ ] 4. An issue with two `next:` labels, or with none while an agent has claimed it, is named as a fault in the labels.
- [ ] 5. Text from comments is printed as data, with its author, shortened to 600 characters, and without control characters.
- [ ] 6. It only reads. A case with a stand-in for `gh` fails if a writing call is made.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `scripts/coordination-look.py`, `scripts/test_coordination_look.py`, `plugins/sdlc/scripts/check.sh` (one job)
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1513: One command shows what is new between the sessions. The joined batch of 21 passed 172 selected checks and 89 checks of the design gate on the Mac. Commit fe4c48432516a84b4e266b23c802ebf978b22ca0 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
