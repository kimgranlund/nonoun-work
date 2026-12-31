---
id: T-1627
issue: 1259
title: "repository: the checks on a Mac start Git without the starter of Apple"
type: chore           # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
claimed_by: nonoun-author 2026-12-31
branch: lane/T-1627-t1627
worktree: .worktrees/T-1627-t1627
---

## Goal
The full check on a Mac ends much sooner, with the same tests.

## Intent
- Do: Let `check.sh` and `check-design.sh` put the program folder of Git (`git --exec-path`) first on PATH, when `git` is the starter at `/usr/bin/git` on macOS.
- Non-goals: A change to what the commands of the plugins do for users; Linux; another version of Git; the `bin` folder of the developer tools, because it also holds Python and compilers.
- Done when: the criteria below hold.

## Context
`/usr/bin/git` on macOS is a small program that looks for the real Git and starts it. Measured on 31 December on a Mac with 20 cores: 13 ms a call against 6 ms for the real one. The tests call Git many thousand times. The case `mutants_3` of `lanes.py`, run both ways at the same time, took 482 s with the starter and 305 s without (CPU 413 s and 286 s), with the same lines printed. Do not use a link to the real Git in a folder of its own: started that way it looks for its templates and commands in another place, new repositories get no `hooks` and no `info` folder, and nine jobs fail. The folder that `git --exec-path` prints holds `git`, `git-*`, `scalar` and `mergetools`, and Git puts it first on PATH itself for the programs it starts.

## Acceptance criteria
- [ ] 1. On a Mac where `git` is `/usr/bin/git`, every job of `check.sh` and every check of `check-design.sh` finds the Git of that folder first, and no other program changes. A case shows both. A repository made in the check has its `hooks` and `info` folders.
- [ ] 2. When `git --exec-path` fails, names no folder or a folder without a `git` that runs, on Linux, and when `git` is not `/usr/bin/git`, PATH stays as it is and the check runs. One case each.
- [ ] 3. Nothing is written for this: no folder, no link and no setting of the user.
- [ ] 4. `test_missing_node` in `scripts/test_check_handover.py` passes with either Git first on PATH. It links to the Git it finds, and today it fails with exit 128 from `git clone` when that is the one in the program folder.
- [ ] 5. The run record or the first lines of the output say which Git was used.
- [ ] 6. The six lanes jobs, old and new on the same Mac at a comparable load: the report gives both times.

## Constraints
- Files: `plugins/sdlc/scripts/check.sh`, `scripts/check-design.sh`, `scripts/test-check-design.sh`, `plugins/sdlc/scripts/check_select.py`, `scripts/test_check_handover.py`
- Shared: `changelog.d/**`, `plugins/sdlc/AGENTS.md`, `docs/references/sdlc-internals.md`
