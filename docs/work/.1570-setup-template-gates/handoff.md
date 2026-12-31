---
id: T-1570
issue: 1139
title: "repository: a change to a frozen setup text is found before the hand over"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A changed text for old projects turns red in seconds, not after an hour in the long check.

## Intent
- Do: Let `scripts/check-handover.py` run the three `legacy` gates of `onboard.py` when that file changed.
- Non-goals: The other gates of `onboard.py`; a change to the frozen texts or to `LEGACY_BYTES`; a general rule for every slow test.
- Done when: the criteria below hold.

## Context
In batch 5 on 2026-12-30 #1108 changed the lane sentence in both setup templates. The first one is frozen: a project without a declared layout must get the files of 1.0.21 byte for byte. The job `onboard` turned red after 1,059 seconds in the long check of the whole batch. The three gates whose names start with `legacy` find it, and alone they take 6 seconds. `onboard.py selftest` has no way to run chosen gates.

## Acceptance criteria
- [ ] 1. `onboard.py selftest --gate <name>` runs the named gates only and may be repeated. An unknown name ends with an error and lists the names. Without the option all gates run as before.
- [ ] 2. `check-handover.py` runs the three `legacy` gates when `plugins/sdlc/scripts/onboard.py` changed, and names the frozen template and the way to repair it when one is red.
- [ ] 3. With the text of #1108 at `fc4eb7ac` the check is red. With the text of the batch after the repair it is green.
- [ ] 4. A case is red without the new rule, and a change that does not touch `onboard.py` does not start the gates.

## Constraints
- Files: `plugins/sdlc/scripts/onboard.py`, `scripts/check-handover.py`, `scripts/test_check_handover.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1570: The frozen setup text is checked before the hand over. While joining I changed two lines: main() named GATES, which made check.py and settings_check red, and the usage text named a flag that only tests use. T-1577 (#1150) makes the handover check find this. Commit 6982cc77007a9c2d0d6c8780ce36a188225632c2 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
