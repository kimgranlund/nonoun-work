---
id: T-1585
issue: 1169
title: "sdlc: open, finish and land show that the roadmap was not refreshed"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A team does not plan from an outdated roadmap without knowing it.

## Intent
- Do: Let the lane commands pass on the line about a failed refresh of the roadmap that `tickets.py` prints.
- Non-goals: Retrying the refresh, making the refresh a condition of a landing, other warnings.
- Done when: the criteria below hold.

## Context
With tickets kept as GitHub issues, a claim, release or close can end with exit 0 and print `roadmap not refreshed: <error>; run tickets.py roadmap`. The lane commands show only lines that begin with `warning:`, so this one is dropped. The open question is line 2279 of `docs/work/NOTES.md`, and the report of T-1579 recommends the check.

## Acceptance criteria
- [ ] 1. The report shows first, with a forced failure of the refresh, what `lanes.py` open, finish and land print today.
- [ ] 2. After the change each of the three prints the line once, with the error and the command that repairs it, and its exit status is as before.
- [ ] 3. A run in which the refresh works prints no such line.
- [ ] 4. Other output of `tickets.py` that was dropped on purpose is still dropped.
- [ ] 5. Each case is in the tests and is red without the change. No test reaches GitHub.

## Constraints
- Files: `plugins/sdlc/scripts/tickets.py`, `plugins/sdlc/scripts/lanes.py`, `plugins/sdlc/scripts/lanes_tests/**`
- Shared: `changelog.d/**`

## Outcome

2026-12-31 · lane: full L1 · verdict: closed by reason (T-1585: Opening, finishing and landing a lane now show one line when the roadmap could not be refreshed, and the command that repairs it. Commit 4edec53dd31fd720aac003ddcd52b148dde077f0 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
