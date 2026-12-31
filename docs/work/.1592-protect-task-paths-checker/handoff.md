---
id: T-1592
issue: 1182
title: "sdlc: a landing that changes the task path checker is checked with main's own copy first"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
Nobody can remove an instruction from a skill and weaken the checker that guards it in one unnoticed change.

## Intent
- Do: Add `plugins/sdlc/scripts/task_paths.py` to the protected files in the settings block of `AGENTS.md`, and look whether another checker that reads shipped files is missing there too.
- Non-goals: Changing what the checker tests, protecting files that judge nothing, a new setting.
- Done when: the criteria below hold.

## Context
Found by T-1587 at line 2066 of the notes: the protected patterns match `plan_check.py` and miss `task_paths.py`, although `docs/references/sdlc-internals.md` says that both read shipped files.

## Acceptance criteria
- [ ] 1. In a disposable copy the PR shows the fault: an instruction is removed from the ask skill and the checker is weakened in the same change, and the landing does not stop for the gate files. With the new pattern it stops and names the file.
- [ ] 2. The PR lists every script that `docs/references/sdlc-internals.md` names as a reader of shipped files, and says for each whether a pattern matches it. Every one that judges a landing is protected.
- [ ] 3. The patterns stay as short as the present ones, and the settings block does not grow by more than 60 bytes.

## Constraints
- Files: `AGENTS.md`, `docs/references/sdlc-internals.md`
- Shared: `changelog.d/**`

## Outcome

2026-12-31 · lane: full L1 · verdict: closed by reason (T-1592: Five more scripts that judge other files are protected, for 60 bytes of settings. Commit cf8bada30a2ba6d47b24b1ed737572837c49d69b is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
