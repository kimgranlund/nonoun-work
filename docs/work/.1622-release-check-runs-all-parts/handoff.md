---
id: T-1622
issue: 1249
title: "repository: the release check runs all three parts after a red one"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
One run shows every fault of a release, and a repeat runs only what was red.

## Intent
- Do: Let the local release check go on with the design gate and the browser suite after a red part, as it already does with `--changed`.
- Non-goals: A green result for a red run; a tag with a red part; a change to `--changed`; fewer checks.
- Done when: the criteria below hold.

## Context
On 31 December the full check of 1.0.101 ended after 39 minutes with one red job of 179, a known one that depends on load. The design gate and the browser suite had not run, though nothing in them needs that job. The repeat then took another 25 minutes, 19 of them for these two parts. `release()` in `scripts/release-check-local.py` returns at the first red part.

## Acceptance criteria
- [ ] 1. After a red full check the design gate and the browser suite still run, and the command ends with an exit code other than 0.
- [ ] 2. Each of the three `release report:` lines appears, with ok or FAILED, also when an earlier part was red.
- [ ] 3. `--resume` on the same commit takes over a green design gate and a green browser suite and runs only what was red. It takes over nothing when the commit, the Node version or the options differ. Each rule has a case that is red without it.
- [ ] 4. An interrupt (Ctrl-C or TERM) ends the whole command and starts no further part.
- [ ] 5. A part that refuses to start, such as a missing Playwright folder, is reported as not run, never as ok.
- [ ] 6. The release guide describes the repeat in one or two sentences.

## Constraints
- Files: `scripts/release-check-local.py`
- Shared: `changelog.d/**`, `docs/references/release.md`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1622: Read in full. After a repair commit --resume repeats only failed and affected jobs, and an interrupt keeps completed parts. Its own cases and the long check of the joined batch are green on the Mac. Commit 6baf8a792db51a1e6a9325e07ee8a5db256fefe9 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
