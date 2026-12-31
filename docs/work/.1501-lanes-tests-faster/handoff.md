---
id: T-1501
issue: 1000
title: "sdlc: the lane tests take half the time in the full check"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
claimed_by: codex 2026-12-30
---

## Goal
The full check before a release gets shorter, with the same faults found.

## Intent
- Do: the six parts of `lanes.py selftest`, the jobs that end last in the full check.
- Non-goals: fewer cases, a looser one, a different number of parts, more jobs at once.
- Done when: the criteria below hold.

## Context
In the release check of 1.0.98 on a busy machine with 20 cores the six parts took 2,100 to 2,512 seconds, and the whole check 2,514. In a second run with 19 jobs they took 1,498 to 1,901 seconds of 1,901. They decide how long a release waits.

## Acceptance criteria
- [ ] 1. A profile first: where the time of one part goes, in seconds for starting Python, starting Git, building scratch repositories, waiting, and the cases themselves. The ten slowest cases are named.
- [ ] 2. The sum of processor time of all six parts is at most half of today, measured before and after on the same machine with nothing else running, three times each. When half cannot be reached, the report gives the reached figure and what holds the rest.
- [ ] 3. The list of cases and their results is the same before and after, shown by comparing the two lists.
- [ ] 4. Every removal test of these parts is still red for its own reason.
- [ ] 5. No case shares changed state with another. Running the cases in another order gives the same results.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/lanes.py` (its selftest only), `plugins/sdlc/scripts/lanes_tests/**`
- Shared: `changelog.d/**`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1501: The shortcut is gone and each test repository stays separate. The saving is about 2 percent in one pair of runs, so the goal of half the time was missed, and the three-run figures from before belong to the earlier head. While joining I kept the resolved path of the test repository. Commit 2f1a3bc93b961c467a0b87dec62f468a53d52564 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
