---
id: T-1540
issue: 1060
title: "design: ui-anatomy tells an old way of naming a table from no name"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
The warning says what is really wrong with the table.

## Intent
- Do: tell a table named by `summary` from one without a name.
- Non-goals: accepting `summary`; new rules.
- Done when: the criteria below hold.

## Context
Found by codex in the review of the old notes on 2026-12-30 (#1039, `docs/reports/2026-12-30-note-verdicts.md`, line 2245 there). The commands are in the report. A browser gives a grid with only `summary="Sales"` the name Sales. The rule says `a grid without a name`.

## Acceptance criteria
- [ ] 1. A grid named only by `summary` gives its own message: it has a name, by an old way, and which ways to use instead.
- [ ] 2. A grid without any name gives the message of today, and one with a label or a caption gives none. One case each.
- [ ] 3. The guide of the page check says the same.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/ui-anatomy/scripts/page-rules.mjs`, `plugins/design/skills/ui-anatomy/references/page-check.md`, `plugins/design/skills/ui-anatomy/scripts/check.mjs`
- Shared: `plugins/design/changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1540: Read in full. In batch 3 the long check (46 jobs) and the design check passed on the joined commit. Commit 4e63e6104feb9f22ac4a19ae24cf4d603914efd3 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
