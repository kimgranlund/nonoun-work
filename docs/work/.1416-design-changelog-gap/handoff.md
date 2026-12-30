---
id: T-1416
issue: 807
title: "design: the change history gets its missing versions"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-28
claimed_by: codex 2026-12-30
---

## Goal
The change history of the design plugin has an entry for every version that was released.

## Intent
- Do: add the sections 0.15.0 and 0.15.1 from the release reports and the commits.
- Non-goals: rewriting other entries.
- Done when: the criteria below hold.

## Context
The maintainer chose "Ticket it" for learning 16 on the What shipped page on 2026-12-28. `plugins/design/CHANGELOG.md` goes from 0.14.0 (2026-12-18) to 0.16.0 (2026-12-19). 0.15.0 came with release 1.0.59.

## Acceptance criteria
- [x] 1. (done on `main` by nonoun-author on 2026-12-30) Both sections stand in their place, each with its marketplace release and a link to its report.
- [ ] 2. A check compares the versions of all release reports with the change history of each plugin and is red when one is missing. Other gaps that it finds are listed in the report.

## Constraints
- Criterion 1 is done. What is left is the check of criterion 2. It edits no history file. A gap that it finds goes into the report and into a short list in the check, so that it is green today and red for a new one.
- Files: `scripts/check-packaging.py`
- Build on the branch of T-1487 (#975) with the newest `main` merged in, which changes `scripts/check-packaging.py` too.
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1416: Read at this commit, no finding. The joined checks of all 20 changes passed: 168 jobs, the design gate and the browser checks of the changed skills. Commit e977c96a2ce9aceea720a2e2b2d9cc61e7867267 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
