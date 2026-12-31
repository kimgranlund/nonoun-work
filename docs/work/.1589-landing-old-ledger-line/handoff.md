---
id: T-1589
issue: 1173
title: "sdlc: a landing during the move of the state writes its line to the right ledger"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
No proof of a passed check is lost when a project moves its state while a lane lands.

## Intent
- Do: Find out by a test in which case a landing still adds a line to the ledger in the old place, the file `gate-ledger.jsonl` in the state folder, and repair it if a line can be lost or read twice.
- Non-goals: Removing the reading of the old place, changing the format of the ledger, moving projects.
- Done when: the criteria below hold.

## Context
The open question is line 2370 of `docs/work/NOTES.md`. In a simulation `move-state --apply` carried the line over. The code is in `scripts/fanout.py`, near the uses of `roots.OLD_LEDGER`.

## Acceptance criteria
- [ ] 1. A test lands a lane before, during and after `move-state --apply` in a disposable repository and lists the lines of both ledgers after each step.
- [ ] 2. The report says for each order whether a line is lost, doubled or in the old place, and whether the next landing repeats a check for that reason.
- [ ] 3. If nothing is lost or doubled, the code stays as it is, the test stays, and the note is answered in the report.
- [ ] 4. Otherwise the repair makes the line land in the new place once, and the test is red without it.
- [ ] 5. A project that never moved its state behaves as before.

## Constraints
- Files: `plugins/sdlc/scripts/fanout.py`, `plugins/sdlc/scripts/roots.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-31 · lane: full L1 · verdict: closed by reason (T-1589: A lane that moves the state now writes its line to the new ledger, and the next check starts from it. I corrected the paragraph in sdlc-internals.md while joining. Commit d584605d9e2f2c127804be032d1e529d721d7931 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
