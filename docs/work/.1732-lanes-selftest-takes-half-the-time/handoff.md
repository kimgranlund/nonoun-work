---
id: T-1732
issue: 1474
title: "sdlc: the tests of the work folders take half the time"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-02
---

## Goal
A maintainer waits half as long for the check before a change lands.

## Intent
- Do: Measure where the time of `lanes.py selftest` goes, name the three largest causes, and repair them in the tests and their fixtures. Likely ones: each case sets up its own repository step by step, and starts Git or Python many times for one answer. A prepared repository that is copied may replace the set-up.
- Non-goals: Fewer cases, a weaker comparison, a case that depends on another one, a change to what `lanes.py` does, more parts at the same total cost.
- Done when: the criteria below hold.

## Context
In the long check of 1 January on a Mac with 20 cores the ten parts `lanes-1` to `lanes-10` took between 1,077 and 1,378 seconds each, together about 12,500 seconds. The next slowest job took 700 and then 484. The ten parts alone decide how long every landing waits. Git starts slower on a Mac than on Linux, so count the started programs as well as the seconds: that number holds on both. Put one short entry under "Change list entry" in the pull request when the guidance file of the plugin is outside your files. Name the exact command of a new test in the pull request when its list stands outside your files, and the maintainer adds it when joining.

## Acceptance criteria
- [ ] 1. The pull request shows a table: seconds and number of started programs per part, before and after, on the same machine, each measured twice.
- [ ] 2. The sum over all ten parts is at most half in started programs or in seconds, or the pull request shows with numbers what stands against it.
- [ ] 3. `selftest --list` prints the same cases before and after, and `python3 plugins/sdlc/scripts/loosened.py signs` prints no sign, or each line has its reason.
- [ ] 4. For five cases from different files a planted fault in `lanes.py` turns the case red, before and after.
- [ ] 5. Each case still passes alone with `--case`, and the weights of the parts fit the new times.

## Constraints
- Files: `plugins/sdlc/scripts/lanes_tests/**`, `plugins/sdlc/scripts/shards.py`
- Shared: `changelog.d/**`

## Outcome

2027-01-02 · lane: full L3 · verdict: closed by reason (T-1732: The quieter Git calls and the reused folder layouts are in main. All lane tests ran on a Mac in the batch check. Commit f7e87f72c4e56743c1411d8740ab45580ca677a0 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
