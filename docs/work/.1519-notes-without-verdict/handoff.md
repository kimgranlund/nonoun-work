---
id: T-1519
issue: 1025
title: "repository: the notes without a verdict get one"
type: spike           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
Each old note is known to be a fault, no fault, or too old to tell.

## Intent
- Do: one experiment or one look for each row with the verdict "cannot tell".
- Non-goals: a repair; the six rows of T-1515.
- Done when: the criteria below hold.

## Context
The reports `docs/reports/2026-12-30-open-notes-sdlc.md`, `-design.md` and `-rest.md` have 62 rows with "cannot tell". T-1515 (#1021) takes six of the SDLC rows. This ticket takes the other 56. Each row says what is missing.

## Acceptance criteria
- [ ] 1. Each of the 56 rows has a new verdict: a fault today, gone, a choice, or cannot be settled any more. The last one needs a reason.
- [ ] 2. A fault has the shortest commands that show it, run in a scratch copy, and a proposal for a ticket.
- [ ] 3. A row that needs a Mac, a real browser or a paid call is listed for nonoun-author with the exact command.
- [ ] 4. Faults of the same place are joined into one proposal. The proposals are sorted by what they cost a user.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `docs/reports/` (one new report)
- Shared: `docs/README.md`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1519: The old notes have a verdict, and the real problems became tickets. The joined batch of 21 passed 172 selected checks and 89 checks of the design gate on the Mac. Commit 9e307725fe89830389762a768e960cccd35cf17a is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
