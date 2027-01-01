---
id: T-1636
issue: 1278
title: "sdlc: the lowest Git version is known, stated and checked"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A person with an older Git learns at the start what works, instead of meeting an unclear error in the middle of a lane.

## Intent
- Do: Find the lowest Git with which each part of sdlc works, state it in one place, and let the parts that need a newer one say so.
- Non-goals: Support for a Git older than 2.31; a rewrite of commands that work; the other plugins.
- Done when: the criteria below hold.

## Context
Nothing states a lowest version. T-1635 showed that Git 2.47.3 and 2.56.1 differ in a way that broke `onboard` in one layout, and its first repair would have needed Git 2.36 for every lane command. Known so far from the manuals, not tried: `rev-parse --path-format` needs 2.31, `worktree list -z` needs 2.36, `merge-tree --write-tree` needs 2.38, which `lane_view.py` uses and answers with `?` on an older Git. Ubuntu 22.04 comes with 2.34.1, Debian 12 with 2.39, Debian 13 with 2.47. Builds from source or from a distribution's package are fine on your machine. T-1635 lands first.

## Acceptance criteria
- [ ] 1. The pull request shows a table: each Git command or option in `plugins/sdlc/scripts` that is newer than 2.31, where it is used, which version brought it, and whether the code has another way without it.
- [ ] 2. The fast tier runs with Git 2.34.1 and with one version near 2.39. Each failure is explained: a fault of the scripts, or of a test that uses a newer Git itself.
- [ ] 3. One lowest version is chosen from that and stated once in `plugins/sdlc/references/`, with the parts that need more.
- [ ] 4. `onboard.py check` and `lanes.py open` name the version found and the version needed when Git is too old, before anything is written. A case with a stand-in `git` shows it.
- [ ] 5. No additional Git call in a command that works today, except where the version is asked once.
- [ ] 6. A case fails when a script starts using one of the newer options from the table without being listed.

## Constraints
- Files: `plugins/sdlc/scripts/onboard.py`, `plugins/sdlc/scripts/lane_view.py`, `plugins/sdlc/scripts/lane_shared.py`, `plugins/sdlc/scripts/lane_opening.py`, `plugins/sdlc/scripts/lanes_tests/**`, `plugins/sdlc/references/**`
- Shared: `changelog.d/**`, `plugins/sdlc/AGENTS.md`

## Outcome

2027-01-01 · lane: full L2 · verdict: closed by reason (T-1636: Read in full and checked on the Mac with two other pull requests. Commit 0aaa6c662f0e841b562ce37ba1e6b510e2c017af is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
