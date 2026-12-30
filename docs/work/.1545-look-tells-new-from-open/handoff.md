---
id: T-1545
issue: 1091
title: "repository: a coordination look says news only when something changed"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
Exit 10 of `scripts/coordination-look.py` means that something changed since the last look, so a scheduled look can stop at once when nothing did.

## Intent
- Do: Remember the queue lines of the last look beside its time, mark what is new, and answer 0 when nothing is new.
- Non-goals: A change of the labels or of the rules in #824; writing to GitHub; hiding open items.
- Done when: the criteria below hold.

## Context
On 2026-12-30 two looks in a row returned 10. The second had no new comment and no new hand over: `queues()` prints every open item with `next:<side>` and every open review request, and `look()` returns 10 when there is any line. With 20 items open for days, the answer 0 never comes, and each scheduled look has to be read and compared by hand.

## Acceptance criteria
- [ ] 1. Two looks in a row with the same open items: the first returns 10 and the second returns 0. A case shows it and fails on the old script.
- [ ] 2. A new comment, a new item for this side, a new head of a pull request with a review request, and a new label fault each return 10, and the output marks that line as new. One case for each.
- [ ] 3. An item that left the queue and came back counts as new.
- [ ] 4. A quiet look still says in one line how many items are open for this side, so nothing is forgotten.
- [ ] 5. With `--since` the saved state is neither used nor changed, as today, and the help says what then counts as new.
- [ ] 6. A saved state of the present form is read without an error. An incomplete look returns 2 and leaves the saved state as it was.

## Constraints
- Files: `scripts/coordination-look.py`, `scripts/test_coordination_look.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1545: Read in full. In batch 4 the long check (173 jobs) and the design check (56 checks) passed on the joined commit. Commit 7f0489ddb5cc67785e443f2abc4bab6e12531740 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
