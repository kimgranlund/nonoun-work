---
id: T-1619
issue: 1244
title: "repository: a joined batch names the commit it is checked against"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
After a repair only the failed and affected jobs run again, also when main has moved.

## Intent
- Do: Let `join-prs.py` print and record the full commit of the base in its commands in place of `main`.
- Non-goals: A change to which jobs are selected; a rerun against another base.
- Done when: the criteria below hold.

## Context
The long check of a batch runs with `--changed main`. On 31 December new tickets went to `main` during that check. After the repair `check.sh --changed main --rerun` was refused with `partial record is for 97bae54a3`, because `main` was another commit by then. With the commit in place of the name it ran five jobs and took over 174 results.

## Acceptance criteria
- [ ] 1. The command that `join-prs.py` prints holds the full commit of the base.
- [ ] 2. It also prints the command for a rerun after a repair, with the same commit.
- [ ] 3. A case moves `main` between the check and the rerun. The rerun takes over the green jobs, and it is red with the name in place of the commit.
- [ ] 4. `--add` and `--continue` keep the first base, or say plainly that a new one holds and the whole check has to run.
- [ ] 5. The maintainer guide shows the new commands.

## Constraints
- Files: `scripts/join-prs.py`, `scripts/test_join_prs.py`
- Shared: `changelog.d/**`, `docs/references/**`

## Outcome

2026-12-31 · lane: full L1 · verdict: closed by reason (T-1619: Read in full and green in the long check of the joined batch. The release guide now names the pinned base as well. Commit fc9b385c0aa83b303a23f6974286cbfec4bcce04 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
