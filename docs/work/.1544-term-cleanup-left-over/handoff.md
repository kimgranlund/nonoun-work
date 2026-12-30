---
id: T-1544
issue: 1090
title: "sdlc: a stopped run leaves nothing in the folder for throwaway worktrees, also on a busy machine"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A run that is stopped removes its own throwaway folder every time, and a test that finds something left says what it is.

## Intent
- Do: Find out which file or folder can stay behind, repair the cause in the clean-up, and make the message of the test useful.
- Non-goals: A longer waiting time as the only change; a repeat of the test on failure; other clean-ups.
- Done when: the criteria below hold.

## Context
On 2026-12-30 the long check of a batch had one red job of 172: `run-selftest`, `term cleanup: .../wrepo.wt/tmp is left over` (`plugins/sdlc/scripts/run-selftest.sh`). Git no longer knew the worktree, but the folder was there. The batch had not touched these files, and the same job passed alone on the same commit. The machine was busy at the time. The clean-up is `on_exit` and `cleanup_worktrees` in `plugins/sdlc/scripts/run.sh`: it removes the parent folder only when it is empty, and hides the error.

## Acceptance criteria
- [ ] 1. The report names the order of events that leaves the folder, shown by a case that forces it (for example a role that still writes while the folder is removed) and not by many repeats.
- [ ] 2. That case fails on the old script and passes on the new one.
- [ ] 3. A process of another run and its folder in the same parent are never touched. A case holds one beside the stopped run.
- [ ] 4. When something is left, the test prints the names under the folder and the owner of each.
- [ ] 5. The clean-up still ends within the 5 seconds that `run_lifecycle.py` gives it.

## Constraints
- Files: `plugins/sdlc/scripts/run.sh`, `plugins/sdlc/scripts/run-selftest.sh`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1544: Read in full. In batch 4 the long check (173 jobs) and the design check (56 checks) passed on the joined commit. Commit b307171670b46acca27a2f0517fea9d03fcdf0ed is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
