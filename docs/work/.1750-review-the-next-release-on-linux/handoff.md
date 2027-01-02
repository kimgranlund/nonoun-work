---
id: T-1750
issue: 1503
title: "review: the whole release check runs on Linux before the next release"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-02
---

## Goal
A fault that only Linux shows is known before the release starts, and not during it.

## Intent
- Do: Run the whole check of the repository on main, as `docs/references/release.md` describes it for Linux, and report every red or left-out part with its cause.
- Non-goals: A tag, a release, a version number; paid minutes on GitHub; repairing a check by making it weaker.
- Done when: the criteria below hold.

## Context
The next release holds more than fifty changes. Its long check ran on a Mac. Two parts behave differently on Linux: the search for programs in a folder now uses `lsof -b`, and five cases of `scripts/test_check_handover.py` are left out on a Mac and must run on Linux. Start when a comment in #824 says that the joined batch is in main.

## Acceptance criteria
- [ ] 1. The report names the commit, the versions of Python, Node, Git and Bash, and for each job its result and time.
- [ ] 2. The five cases of `scripts/test_check_handover.py` ran and none was left out.
- [ ] 3. Each red job ran a second time alone, and the report says whether it is a fault, a missing tool or chance, with the evidence.
- [ ] 4. A job that cannot run in the cloud is named with what is missing.

## Constraints
- Files: `docs/reports/**`
- Shared: none

## Outcome

2027-01-02 · lane: full L2 · verdict: closed by reason (T-1750: The Linux results of both release snapshots are recorded. They covered 1.0.103 before its tag. Commit b1582d91862d5078ed6d79fc06d9e9048e118335 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
