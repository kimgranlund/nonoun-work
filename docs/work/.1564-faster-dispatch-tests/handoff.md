---
id: T-1564
issue: 1130
title: "sdlc: the tests of dispatch.py take much less time"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
Every long check gets shorter, with the same faults found.

## Intent
- Do: Speed up the selftest of `dispatch.py`.
- Non-goals: Fewer or looser cases; a different number of parts; more jobs at once; a change to what the script does.
- Done when: the criteria below hold.

## Context
In the long check of batch 4 on 2026-12-30 the three parts took 1,161, 839 and 932 seconds on a busy machine with 20 cores, and in batch 3 between 745 and 1,102. After the lane tests (#1000) and the ticket tests (#996) they are the next largest block. The same questions as in #996 fit: how often a whole folder is copied, a Python started or a Git repository made.

## Acceptance criteria
- [ ] 1. A profile first: where the time of the selftest goes, in seconds for copying, starting Python, starting Git and the cases themselves.
- [ ] 2. The sum of processor time of its three parts is at most 60 percent of today, measured before and after on the same machine with nothing else running, three times each. If less is possible without a weaker test, the pull request says what stands in the way and what it reached.
- [ ] 3. No case is lost: the list of case names before and after is compared, and each case that was joined or moved is named. For ten rules of the script, picked across the file, taking the rule out still turns the same case red as before.
- [ ] 4. No case shares changed state with another. Running the cases, or the parts, in another order gives the same results.

## Constraints
- Files: `plugins/sdlc/scripts/dispatch.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1564: Read in full, joined with twelve others, and green in 178 jobs and 27 design checks. Commit 34fe64f022ecb9279d5a0df2939189a84b44ddd8 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
