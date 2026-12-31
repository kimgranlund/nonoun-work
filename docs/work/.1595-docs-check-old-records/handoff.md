---
id: T-1595
issue: 1193
title: "sdlc: the document check keeps finished records apart"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A warning of the document check is something that a person can still correct.

## Intent
- Do: Count the link warnings in finished records in one line, and list them only on request.
- Non-goals: Fewer checks on open documents; a change to finished records; a change to errors.
- Done when: the criteria below hold.

## Context
`python3 plugins/sdlc/scripts/docs_check.py` prints 61 warnings here, and 53 of them are links that no longer resolve. Many stand in folders of closed tickets, which nobody may rewrite. So the list never gets shorter and people stop reading it.

## Acceptance criteria
- [ ] 1. The report says first how the present warnings divide: closed ticket folders, dated reports, open documents.
- [ ] 2. A link warning in the folder of a closed ticket is counted in one summary line with its number. An option lists them as today.
- [ ] 3. A link warning in any other document is printed as today. An error in a closed ticket folder stays an error.
- [ ] 4. `--base` keeps its meaning: a warning that the change adds is always printed in full, also in a closed folder.
- [ ] 5. The exit codes stay the same. For each new rule a case is red without it.

## Constraints
- Files: `plugins/sdlc/scripts/docs_check.py`, `docs/references/sdlc-internals.md`
- Shared: `changelog.d/**`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1595: Read in full, joined with twelve others, and green in 178 jobs and 27 design checks. Commit 88d4b8d8fd903af13980da80c64ac421bbb23415 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
