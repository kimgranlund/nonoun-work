---
id: T-1452
issue: 902
title: "sdlc: a stray backtick in a release report hides no failure"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
The collector of the release page reads the cells of a report row where GitHub shows them.

## Intent
- Do: split a row at the pipes as GitHub does.
- Non-goals: a full Markdown reader; changes to the page.
- Done when: the criteria below hold.

## Context
`cells()` in `plugins/sdlc/scripts/digest.py` takes a pipe inside a code span as text. GitHub splits a row at every pipe without a backslash first and looks for code spans later. This row gives two cells here and three on GitHub:

    | T-1163 | an open ` tick | `fail` |

It then counts as unreadable, and its `fail` does not reach the first line of the page. Seen on 2026-12-29 with a direct call. No real report has such a row yet. #432 brought the rule of today: read it first and keep what it repaired.

## Acceptance criteria
- [ ] 1. The row above gives three cells, the last one with `fail`. The case is red with the code of today.
- [ ] 2. A pipe without a backslash splits the row, also inside a code span. A pipe with a backslash never does. The report shows how GitHub renders the rows of the cases, from its Markdown API.
- [ ] 3. A row whose number of cells differs from the heading is still named as unreadable and never guessed.
- [ ] 4. `digest.py collect` gives the same output as before for the last ten release reports in `docs/reports/`, or the report names each difference and says which side is right.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/digest.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Built by codex in PR #910, checked by nonoun-author at f3a85320b, merged with 1cd7423d6. Read in full. The comparison over ten releases and the rows from GitHub settle it.) · verifier: none · base: none
- Changed: see commits
- Commits: none
