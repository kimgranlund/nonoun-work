---
id: T-1494
issue: 985
title: "sdlc: a check of the repository cannot start in a copy that lacks its script"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
A new repository check in `check.sh` is guarded without its author having to think of it.

## Intent
- Do: one place in `check.sh` that starts the checks of the root `scripts/` folder and holds the guard.
- Non-goals: a change of which checks a landing or a release runs, a faster check.
- Done when: the criteria below hold.

## Context
`check.sh` also runs in small test copies without the root `scripts/`. T-1482 added the check `spelling` without a guard. Alone it looked green, and in the joined batch `check_select` was red. The guard "script exists and `.git` exists" is now written by hand at `prepare-release`, `join-prs`, `read-release-back` and `spelling`.

## Acceptance criteria
- [ ] 1. The four checks and every other one that needs a file of the root `scripts/` start through one function or list, which holds the guard once.
- [ ] 2. A case adds a check for a script that does not exist, in a scratch copy, and the run stays green and says that it left the check out.
- [ ] 3. In the repository itself a missing script is an error, not a silent skip. A case removes one.
- [ ] 4. The list of started checks in the repository is the same before and after, shown in the report.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/check.sh`, `plugins/sdlc/scripts/check_select.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1494: Read at this commit, no finding. The joined checks of all 20 changes passed: 168 jobs, the design gate and the browser checks of the changed skills. Commit 3f526d40a80f19f9c10657c0b849855ecb941aa4 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
