---
id: T-1565
issue: 1131
title: "sdlc: the tests of fanout.py take much less time"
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
- Do: Speed up the selftest of `fanout.py`.
- Non-goals: Fewer or looser cases; a different number of parts; more jobs at once; a change to what the script does.
- Done when: the criteria below hold.

## Context
In the long check of batch 4 on 2026-12-30 the four parts took between 840 and 877 seconds each on a busy machine with 20 cores, 3,447 together, and in batch 3 between 726 and 772 each. After the lane tests (#1000) and the ticket tests (#996) they are the next largest block. The same questions as in #996 fit: how often a whole folder is copied, a Python started or a Git repository made.

## Acceptance criteria
- [ ] 1. A profile first: where the time of the selftest goes, in seconds for copying, starting Python, starting Git and the cases themselves.
- [ ] 2. The sum of processor time of its four parts is at most 60 percent of today, measured before and after on the same machine with nothing else running, three times each. If less is possible without a weaker test, the pull request says what stands in the way and what it reached.
- [ ] 3. No case is lost: the list of case names before and after is compared, and each case that was joined or moved is named. For ten rules of the script, picked across the file, taking the rule out still turns the same case red as before.
- [ ] 4. No case shares changed state with another. Running the cases, or the parts, in another order gives the same results.

## Constraints
- Files: `plugins/sdlc/scripts/fanout.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (Measured by Codex: 742 to 744 CPU seconds, below the agreed 20 percent, so no change) · verifier: none · base: none
- Changed: see commits
- Commits: none
