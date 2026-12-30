---
id: T-1508
issue: 1013
title: "design, brand-design: four guides that are full get room for the next rule"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
The next rule for these skills fits, and nobody has to cut other text in a hurry.

## Intent
- Do: `ui-geometry` (12 characters left), `ui-colors` (40), `explore-variants` (122) and `check-brand-council` (12).
- Non-goals: a new rule, a changed rule, a higher limit.
- Done when: the criteria below hold.

## Context
`scripts/check-packaging.py` names these guides as nearly full. One more row in any of them stops a merge. Earlier, two guides lost rules when they were shortened. Build on the branch of #1002, which changes `ui-colors`.

## Acceptance criteria
- [ ] 1. Each of these files has at least 500 characters below its limit. The report gives the size before and after.
- [ ] 2. The report has a list of every rule, command, limit and exception that left the main file, with its new place. Nothing is dropped and no meaning changes. A sentence that only repeats another may go, and the list names both.
- [ ] 3. What a reader needs for the usual case stays in the main file. Each moved part has a link that says when to read it, and none lies more than one step away.
- [ ] 4. Every text that a check or another file looks for is still found: the checks of the changed files pass, and `python3 scripts/check-packaging.py` too.
- [ ] 5. A made-up task for each guide, solved once with the old and once with the new text, leads to the same steps.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: the four skill folders under `plugins/design/skills/` and `plugins/brand-design/skills/`, `SKILL.md` and `references/**` only
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1508: Read in full. In batch 3 the long check (46 jobs) and the design check passed on the joined commit. Commit b6392d73b27ea745e5723a656b131d6d73733d0e is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
