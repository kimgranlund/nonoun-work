---
id: T-1635
issue: 1273
title: "sdlc: a bare repository is recognized with an older Git"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
`onboard` and the lanes treat a bare repository the same way with Git 2.47 as with Git 2.56.

## Intent
- Do: Decide whether the repository is bare from the shared Git directory itself, in one place, and use that where the first entry of `git worktree list` decides today.
- Non-goals: Another layout of worktrees; a new lowest version of Git; a change to what is refused.
- Done when: the criteria below hold.

## Context
Found by the Linux run for release 1.0.102 on `6d6e3f1265debf5db13813e56ffc82d65054cf96`: `onboard.py selftest --gate mode-worktrees` fails with Git 2.47.3 and passes with 2.56.1. The case is a bare clone with `extensions.worktreeConfig` where `core.bare` stands only in the worktree config. From a linked checkout, the first entry of `git worktree list --porcelain -z` shows HEAD and a branch on 2.47.3, and `bare` on 2.56.1. `_require_main` and `_bare_checkout` in `onboard.py` read that entry, and so do `worktrees` in `lane_shared.py` and its readers in `lane_claims.py` and `lane_landing.py`. With the older Git, a checkout of the default branch that should be accepted is probably refused as well; nobody has tried that. This ticket blocks the release.

## Acceptance criteria
- [ ] 1. `onboard.py selftest --gate mode-worktrees` and `--gate bare-mode` pass with Git 2.47.3 and with 2.56.1. The pull request shows both versions.
- [ ] 2. In the layout named above, `onboard.py mode live` works in the one checkout of the default branch, and a linked checkout is sent there. A case holds this, with both versions of Git.
- [ ] 3. A case gives the same result when the first entry of the list lacks `bare`, without an older Git on the machine, so that the fault shows on every machine. It fails on the code of today.
- [ ] 4. `lanes.py probe` and the claims give the same answers in that layout with both versions, or the pull request shows why they do not read the mark there.
- [ ] 5. An ordinary repository, a separate Git directory and a submodule behave as before.
- [ ] 6. No additional Git call in an ordinary repository beyond one per command.

## Constraints
- Files: `plugins/sdlc/scripts/onboard.py`, `plugins/sdlc/scripts/lane_shared.py`, `plugins/sdlc/scripts/lane_claims.py`, `plugins/sdlc/scripts/lane_landing.py`, `plugins/sdlc/scripts/lanes_tests/**`
- Shared: `changelog.d/**`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1635: Read in full and checked on the Mac with every selected job, all lanes jobs included. Two repairs while joining: the list of worktrees is read without -z, which needs Git 2.36, and onboard finds a main checkout that is reached through a link. Commit adb180422875f96753712c06b69f9086179b56eb is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
