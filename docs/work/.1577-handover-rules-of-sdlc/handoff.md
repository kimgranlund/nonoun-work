---
id: T-1577
issue: 1150
title: "repository: the handover check runs the rule check of sdlc when its files change"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A change that breaks a rule of the sdlc plugin is found by the builder, before the hand over.

## Intent
- Do: Add `python3 plugins/sdlc/scripts/check.py plugins/sdlc` to `scripts/check-handover.py` for changes in the sdlc plugin.
- Non-goals: The other long jobs of the full check, a faster `check.py`, changed rules.
- Done when: the criteria below hold.

## Context
PR #1140 passed the handover check and was red in the long check of its batch. `main()` of `onboard.py` named `GATES`, so the rule about the path of the settings file no longer saw that code as test code. `check.py` reported nine lines in about 20 seconds on a busy machine. Start after the batch with #1122, #1129, #1133, #1134, #1140, #1144 and #1145 is on main, because several of them change `scripts/check-handover.py`.

## Acceptance criteria
- [ ] 1. A change to any file under `plugins/sdlc/` that `check.py` reads selects the command. A change elsewhere does not.
- [ ] 2. The report gives the seconds of the command on an idle machine. When it needs more than a third of the time allowed for the quick part, it belongs to the slow part, and the output says so when it is left out.
- [ ] 3. A case in `scripts/test_check_handover.py` plants the fault of PR #1140, a normal function that names a table of the selftest, and is red without the new line.
- [ ] 4. The repair text says in one sentence what to do with such a finding.

## Constraints
- Files: `scripts/check-handover.py`, `scripts/test_check_handover.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1577: Read in full; the 150 selected jobs passed on the joined tree. The case with the settings path is the fault that got through in the batch before. Commit 59de318a511a37ebaaa365a378fc03100a6202b1 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
