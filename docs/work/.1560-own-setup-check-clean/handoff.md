---
id: T-1560
issue: 1121
title: "repository: our own setup check has nothing left to report about the folder indexes"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
`onboard.py check` in this repository shows a new problem at once, because the old ones are gone.

## Intent
- Do: Bring the index files under `docs/planning/` and `docs/archive/` into the form that the setup expects.
- Non-goals: The settings block and the length of `AGENTS.md`; `.claude/settings.json`; moving, renaming or removing a document; a change to `onboard.py`.
- Done when: the criteria below hold.

## Context
Seen on 2026-12-30 with `python3 plugins/sdlc/scripts/onboard.py check`: edited are `docs/planning/INDEX.md` and `docs/planning/sdlc/INDEX.md`; missing are `docs/planning/design/INDEX.md`, `docs/planning/dev-tools/INDEX.md` and `docs/archive/CONTEXT.md`; unmanaged is `docs/archive/INDEX.md`. The setup writes these files itself, but `--force` replaces what somebody wrote by hand, so read each one first. Read `docs/CONTEXT.md` before you add a file.

## Acceptance criteria
- [ ] 1. `onboard.py check` names no edited, missing or unmanaged file under `docs/`.
- [ ] 2. Each sentence that somebody wrote by hand in a replaced file still stands, outside the managed block. The pull request lists them, or says that there were none.
- [ ] 3. Every document under `docs/planning/` and `docs/archive/` is named in the index of its folder, and `docs_check.py` reports 0 errors and no more warnings than main.
- [ ] 4. `git diff --stat` shows index and entry files under `docs/` only.

## Constraints
- Files: `docs/planning/**`, `docs/archive/**`
- Shared: none

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1560: Read in full and tested in batch 5. The setup check has nothing left to report under docs. Commit 77f98bd199939cc563d6d49415cbc3e697420736 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
