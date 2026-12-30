---
id: T-1518
issue: 1024
title: "repository: 55 open choices become a few questions for the maintainer"
type: spike           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
The maintainer can settle the open choices in one short round.

## Intent
- Do: read each row with the verdict "a choice", decide what needs a person, and write the questions.
- Non-goals: a change of code, an answer in the name of the maintainer.
- Done when: the criteria below hold.

## Context
The three reports `docs/reports/2026-12-30-open-notes-sdlc.md`, `-design.md` and `-rest.md` have 55 rows with the verdict "a choice". Many are small, and keeping the present behavior is a good answer for them.

## Acceptance criteria
- [ ] 1. Each of the 55 rows is in one of three groups: keep as it is (with the reason and the place in the code), a repair without a choice (with a proposal for the ticket), or a question for the maintainer.
- [ ] 2. There are at most eight questions. Each has two to four answers, the recommended one first, what each answer means for a user, and the evidence. Similar rows share one question.
- [ ] 3. Each question can be understood by a person who knows neither the rows nor the code.
- [ ] 4. A choice that makes a check looser, costs money or publishes something is always a question.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `docs/reports/` (one new report)
- Shared: `docs/README.md`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1518: The open choices became eight questions, and the maintainer answered all of them on 2026-12-30. The joined batch passed all 169 selected checks on the Mac. Commit 02fa36c43c39be52924ea5d052c20472f7c08e07 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
