---
id: T-1470
issue: 937
title: "sdlc: a help text, a link rule and a lane test say what really happens"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
A user finds in the help why a covered gate ran again, and the alias rule reads Markdown as Markdown.

## Intent
- Do: close the three gaps below.
- Non-goals: a change to when a gate runs or to what counts as an alias.
- Done when: the criteria below hold.

## Context
Rows 2205, 2211 and 1970 of `docs/reports/2026-12-30-open-notes-sdlc.md`. (a) The help of `plugins/sdlc/scripts/fanout.py` describes the reuse of a receipt without the condition about a later gate. (b) `alias_rule` in `plugins/sdlc/scripts/docs_check.py` reads line by line, so it warns inside an indented code block and inside a code span that goes over two lines. (c) `case_open_identity_kept` of the lane tests never opens a lane again that came from the `branch:` line of a ticket.

## Acceptance criteria
- [ ] 1. The help names the condition, in the words of the code, and a case compares both.
- [ ] 2. The alias rule is silent in an indented code block and in a code span over two lines, and still warns in the text beside them. A list item with four spaces is text, not code.
- [ ] 3. The lane test repeats a lane opened through a `branch:` line and is red when the identity is not kept.
- [ ] 4. The report names every file of this repository for which the alias rule gives another answer than before, or says that there is none.

## Constraints
docs/reports/2026-12-30-open-notes-rest.md- Files: `plugins/sdlc/scripts/fanout.py`, `plugins/sdlc/scripts/docs_check.py`, `plugins/sdlc/scripts/lanes_tests/**`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L2 · verdict: closed by reason (Built by codex in PR #943, checked by nonoun-author at 176238fb9, merged with c70ee9019. Read in full, the risky parts tried. One of its test cases did not bite in the joined batch, so I changed the case.) · verifier: none · base: none
- Changed: see commits
- Commits: none
