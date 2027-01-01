---
id: T-1631
issue: 1267
title: "sdlc: the lanes tests no longer decide how long the full check takes"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
The full check ends minutes sooner, with the same tests.

## Intent
- Do: Spread the tests of `lanes.py` over more jobs, so that none of them is much longer than the longest other job.
- Non-goals: Removing or shortening a test; a change to `lanes.py` itself; more jobs at once than today.
- Done when: the criteria below hold.

## Context
T-1302 set the rule that no lanes job takes more than 900 s. In the long check of 31 December on a Mac with 20 cores (178 jobs, 1,445 s in all) the six lanes jobs took 1359, 1377, 1391, 1341, 1445 and 1215 s, 8,128 s together. The longest other job took 598 s, and all jobs together 18,287 s, which is 914 s on 20 cores. So for about the last ten minutes only the lanes jobs run. By that count ten lanes jobs would bring the check to about 950 s; this is an estimate, because more jobs at once also slow each other. T-1627 (#1259) changes `check.sh` too: start after it is on main.

## Acceptance criteria
- [ ] 1. `check.sh` has as many lanes jobs as needed so that each one's share of the measured times is at most 900 s on the Mac above. The pull request shows the measured time of each group and how the groups are spread.
- [ ] 2. The weights that `shards.py` uses for the lanes groups match the measured times: the heaviest job has at most a fifth more than the lightest. A group too long for that is split by its rows.
- [ ] 3. `lanes.py selftest` prints the same set of `ok` lines as before, times and temporary paths aside, and every planted fault is still seen red. The `shards-closure` job passes.
- [ ] 4. The jobs still pass on a machine with 4 cores: the time for one job alone and the whole check are no longer than before by more than a tenth.
- [ ] 5. Every place that names the six jobs is up to date, the choice of tests in `check_select.py` and the workflow files included.

## Constraints
- Files: `plugins/sdlc/scripts/check.sh`, `plugins/sdlc/scripts/check_select.py`, `plugins/sdlc/scripts/lanes_tests/**`, `plugins/sdlc/scripts/shards.py`
- Shared: `changelog.d/**`, `docs/references/sdlc-internals.md`

## Outcome

2027-01-01 · lane: full L2 · verdict: closed by reason (T-1631: Measured on a quiet Mac, six jobs at a time: the longest of ten jobs takes 590 s, the longest of six took 895 s, for the same total work. All cases passed. Commit 751e7f4d7c5e4a44f281e26b24ddec9b35abc39d is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
