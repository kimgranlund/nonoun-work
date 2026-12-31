---
id: T-1499
issue: 996
title: "sdlc: the ticket tests take half the time in the full check"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
---

## Goal
The full check before a release gets shorter, with the same faults found.

## Intent
- Do: the seven parts of `ticket_issues.py selftest`, among the longest jobs of the full check.
- Non-goals: fewer removal tests, a looser one, a different number of parts, a shorter time by more jobs at once.
- Done when: the criteria below hold.

## Context
In the release checks of 1.0.97 and 1.0.98 each part took between 1,145 and 1,701 seconds on a busy machine with 20 cores, and the whole check 42 minutes. For each of the 92 removal tests `run_mutant` copies the whole `scripts/` folder, starts a new Python and runs the case `new` besides its own. The six parts of `lanes.py` take even longer (2,100 to 2,512 seconds) and have a ticket of their own, so this one alone does not shorten the wait.

## Acceptance criteria
- [ ] 1. A profile first: where the time of one part goes, in seconds for copying, starting Python, starting Git and the stand-in for `gh`, and the cases.
- [ ] 2. The sum of processor time of all seven parts is at most half of today, measured before and after on the same machine with nothing else running, three times each.
- [ ] 3. Each of the 92 removal tests is still red for its own reason, shown by comparing the list of results before and after. A removal test whose fault is hidden stays noticed: a case proves it.
- [ ] 4. No case shares changed state with another. Running the parts in another order gives the same results.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/ticket_issues.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1499: Read in full, joined with twelve others, and green in 178 jobs and 27 design checks. Commit b023a10254ac152b70199eb72eea68410c511d21 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
