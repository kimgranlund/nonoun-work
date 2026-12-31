---
id: T-1557
issue: 1116
title: "sdlc: the document check shows which warnings a change adds"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A new warning about a document is seen in the change that causes it.

## Intent
- Do: Let `docs_check.py` compare its warnings with those at a base commit and list the new ones apart.
- Non-goals: A change of any rule or of what is an error; a repair of finished reports or closed tickets: they stay as they were written; a list of accepted warnings that somebody has to maintain.
- Done when: the criteria below hold.

## Context
Checked on 2026-12-30: every run ends with `0 errors, 61 warnings (B-2a 2, D-10 53, D-11 6)`. Nearly all stand in finished reports and closed tickets, which nobody may rewrite. A 62nd warning would only change a number that nobody reads.

## Acceptance criteria
- [ ] 1. With an option that takes a base commit, the output lists each warning that the base does not have, then one line with the number of older ones. Without the option the output is as today.
- [ ] 2. A warning counts as the same when rule, file and text are the same, also when only a line count in the text differs, or when a ticket folder was closed and got its dot. One case for each.
- [ ] 3. A base that does not exist or is no ancestor is refused with the reason. The check of the base writes nothing into the checkout.
- [ ] 4. The quick checks of `scripts/join-prs.py` and `scripts/check-handover.py` use the option and print new warnings. New warnings do not make them fail.
- [ ] 5. The time for both sides together stays under three times that of one run. The report gives both times.

## Constraints
- Files: `plugins/sdlc/scripts/docs_check.py`, `scripts/join-prs.py`, `scripts/test_join_prs.py`, `scripts/check-handover.py`, `scripts/test_check_handover.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1557: The document check shows only the warnings that a change adds; read in full and used on the batch itself. Commit 09634e3560df754991f9f6fb5709b37d11c571a4 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
