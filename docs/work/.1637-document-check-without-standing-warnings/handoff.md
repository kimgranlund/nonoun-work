---
id: T-1637
issue: 1279
title: "repository: the document check shows no warnings that everybody skips"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A new warning of the document check is seen, because no old ones stand around it.

## Intent
- Do: Clear the warnings that `docs_check.py` prints for this repository on every run, each by its cause.
- Non-goals: Closed ticket folders, whose 51 warnings are already one line; a higher limit to hide a long file; `docs/references/sdlc-internals.md`, which #1259 holds; a change to text that records what happened.
- Done when: the criteria below hold.

## Context
Each run prints 10 warnings and every report calls them older and goes on. Two are B-2a: `docs/work/DECISIONS.md`, where the decisions of Kim are kept, and the folder `docs/work/plan-doc-hardening/`. Two are D-10, links in reports that no longer resolve. Six are D-11, files over 400 lines; `docs/work/NOTES.md` has 2,724 lines and the scripts append to it, so look at who reads and writes it first. Landings on main add entries while you work: move whole past months only, so that the join stays simple.

## Acceptance criteria
- [ ] 1. The pull request lists the 10 warnings with cause and what was done.
- [ ] 2. `docs/work/DECISIONS.md` is a known record with one line about its purpose, and a case of `docs_check.py` holds that a stray file beside it is still reported.
- [ ] 3. The two links either reach the file in its present place or say that it is gone and at which commit it can be read.
- [ ] 4. `NOTES.md` keeps recent entries, and older ones stand in files by month. Every script that reads or appends notes works as before, and a case shows an entry added after the split. No entry is lost: the pull request shows the count before and after.
- [ ] 5. For the other long files: split by subject with every link to them repaired, or the reason why one file is better.
- [ ] 6. `docs_check.py` prints at most the warning for `sdlc-internals.md` and the line about closed folders.

## Constraints
- Files: `docs/work/DECISIONS.md`, `docs/work/NOTES.md`, `docs/work/notes/**`, `docs/work/plan-doc-hardening/**`, `docs/reports/**`, `docs/planning/**`, `docs/specs/**`, `plugins/sdlc/scripts/docs_check.py`
- Shared: `changelog.d/**`, `docs/INDEX.md`, `docs/README.md`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1637: Eight of ten standing warnings are gone, each by its cause. The notes file is T-1638, and the long reference page is the one left. Commit da97da1f2b6ef813e8f028fc54498e772bb84912 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
