---
id: T-1610
issue: 1219
title: "sdlc: the settings check does not depend on which file is newest"
type: bug             # feature | bug | chore | spike | idea
status: ready     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
The check `settings_check` gives the same answer on every machine.

## Intent
- Do: Repair the case in `folder()` that failed for you in T-1603: it expected `two` from `board.summary` and got `one closed`.
- Non-goals: A repeat of a failed check; a longer wait; another order of rows on the board for people.
- Done when: the criteria below hold.

## Context
`board.py` picks the ticket whose files changed last, by the time stamp of the files. On a machine that writes both tickets in the same tick, or whose file system keeps coarse times, either can win. The full check on two other machines passed.

## Acceptance criteria
- [ ] 1. The pull request names the cause with a run that shows it: the two time stamps, and the row that was chosen.
- [ ] 2. If two tickets have the same time, `board.summary` picks by a rule that is written down, and an open ticket goes before a closed one. If the fault is only in the case, only the case changes.
- [ ] 3. A test that gives both tickets the same time is red without the repair and green with it, 20 times in a row.
- [ ] 4. The other places in `plugins/sdlc/scripts/` that pick by newest file are listed, each with what a tie does there.

## Constraints
- Files: `plugins/sdlc/scripts/settings_check.py`, `plugins/sdlc/scripts/board.py`
- Shared: `changelog.d/**`
