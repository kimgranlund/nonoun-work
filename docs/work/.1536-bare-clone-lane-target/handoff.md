---
id: T-1536
issue: 1055
title: "sdlc: a lane in a bare clone always goes to main"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A second lane never lands in the first one.

## Intent
- Do: find the main branch without the order of the worktrees.
- Non-goals: a change for normal clones; an explicit target.
- Done when: the criteria below hold.

## Context
Found by codex in the review of the old notes on 2026-12-30 (#1039, `docs/reports/2026-12-30-note-verdicts.md`, line 2229 there). The commands are in the report. In a bare clone whose main worktree sorts last, `lanes.py open a` goes into `main`, and `lanes.py open b` then goes into `lane/a`.

## Acceptance criteria
- [ ] 1. Two lanes opened one after the other both go into `main`, wherever the main worktree sorts.
- [ ] 2. When the main branch cannot be told, `open` stops and asks for the target. It never takes a lane.
- [ ] 3. An explicit target is kept, and normal clones behave as today.
- [ ] 4. Each rule has a case that is red without it.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/lane_shared.py`, `plugins/sdlc/scripts/lane_opening.py`, `plugins/sdlc/scripts/lanes_tests/opening.py`
- Shared: `changelog.d/**`, `plugins/sdlc/references/worktrees.md`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1536: Read in full. In batch 3 the long check (46 jobs) and the design check passed on the joined commit. Commit 1e74f02a4988b537f16bd003e4b5d9c28e1487cb is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
