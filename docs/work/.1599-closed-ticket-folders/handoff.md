---
id: T-1599
issue: 1200
title: "repository: what the folders of closed tickets cost, and what could replace them"
type: spike           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
The maintainer can decide with numbers whether closed tickets keep their folders.

## Intent
- Do: Measure the cost, find every reader of these folders, and describe the choices. Change nothing.
- Non-goals: Moving or deleting a folder; a change to a command; a decision.
- Done when: the criteria below hold.

## Context
`docs/work/` holds about 1,550 folders of closed tickets, one file each. That is 1,939 of the 6,795 files in the repository. A closed ticket also stands on GitHub as an issue, for the newer ones. Nobody has measured whether the folders slow anything down, or who still reads them.

## Acceptance criteria
- [ ] 1. The report gives the size in git and on disk, and the time of a clone, a checkout, a new worktree, `docs_check.py` and `tickets.py` with these folders and without them, each measured in a copy.
- [ ] 2. It lists every script and document that reads a closed folder, with the line, and says what would break.
- [ ] 3. It says how many closed tickets have no issue on GitHub, so that the folder is the only record.
- [ ] 4. It describes at least three choices, one of them "leave it", each with what it saves, what it loses and the way back. It recommends one.
- [ ] 5. The report is one file in `docs/reports/` that passes `docs_check.py`.

## Constraints
- Files: `docs/reports/**`
- Shared: `docs/INDEX.md`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1599: The folders stay, as the report recommends. No follow-up is needed. Commit 579b6e23715bef0ca5fed381da282299382feaa1 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
