---
id: T-1515
issue: 1021
title: "sdlc: find out whether six suspected gaps in the landing are real"
type: spike           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
For six old notes we know whether a landing can go past a check, with a run that shows it.

## Intent
- Do: one experiment for each note in a scratch repository, and a report.
- Non-goals: a repair. Each real gap becomes its own ticket.
- Done when: the criteria below hold.

## Context
`docs/reports/2026-12-30-open-notes-sdlc.md` has 11 rows with the verdict "cannot tell". Six of them are about the landing: 2073 (reuse of an earlier check result), 2143 (a moved table of removal tests), 2144 (lanes that are registered only in part), 2260 (a conflict resolved by hand, with a conflict marker or a weaker check in it), 2261 (a hand merge of a protected check file) and 2327 (an interrupted landing with a changed roadmap). Each row says which experiment is missing.

## Acceptance criteria
- [ ] 1. Each of the six has the experiment that the row asks for, with the commands, so that another person can repeat it in a scratch repository.
- [ ] 2. Each has one verdict: real, not real, or still open with the reason. A verdict "not real" also has the case that would catch the gap.
- [ ] 3. For each real gap the report has the smallest input that shows it and a proposal for the ticket, with files and criteria.
- [ ] 4. No experiment touches this checkout or a real remote.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `docs/reports/` (one new report)
- Shared: `docs/README.md`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1515: The report says for each of the six suspected gaps whether it is real, and the real ones became tickets. The joined batch passed all 169 selected checks on the Mac. Commit 0712de0da31615b6c4c23270975dc550fa42d0f1 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
