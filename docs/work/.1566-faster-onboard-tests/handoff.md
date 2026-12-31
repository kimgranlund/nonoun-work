---
id: T-1566
issue: 1132
title: "sdlc: the tests of onboard.py take much less time"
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
- Do: Speed up the selftest of `onboard.py`.
- Non-goals: Fewer or looser cases; a different number of parts; more jobs at once; a change to what the script does.
- Done when: the criteria below hold.

## Context
The job `onboard` took 1,133 seconds in the long check of batch 4 on 2026-12-30. It is a fast job, so the check of a single landing waits for it too whenever a change selects it. It has no parts, and one job alone cannot be spread over the cores.

## Acceptance criteria
- [ ] 1. A profile first: where the time of the selftest goes, in seconds for copying, starting Python, starting Git and the cases themselves.
- [ ] 2. The sum of processor time of the job is at most 60 percent of today, measured before and after on the same machine with nothing else running, three times each. If less is possible without a weaker test, the pull request says what stands in the way and what it reached.
- [ ] 3. No case is lost: the list of case names before and after is compared, and each case that was joined or moved is named. For ten rules of the script, picked across the file, taking the rule out still turns the same case red as before.
- [ ] 4. No case shares changed state with another. Running the cases, or the parts, in another order gives the same results.
- [ ] 5. The job stays one job in `check.sh`, or the pull request asks for parts and shows the times with them. It does not change `check.sh` itself.

## Constraints
- Files: `plugins/sdlc/scripts/onboard.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1566: Read in full, joined with twelve others, and green in 178 jobs and 27 design checks. Commit efbbe12465e4f12aad3c0e1cb9d4d39349913326 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
