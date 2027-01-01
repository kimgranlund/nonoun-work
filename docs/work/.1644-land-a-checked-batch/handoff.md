---
id: T-1644
issue: 1290
title: "repository: one command lands a checked batch of pull requests"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
After the long check a batch is on main in one step, and no check is left out by hand.

## Intent
- Do: Add `scripts/land-batch.py`: a preview, then `--go`, like `finish-release.py`. It brings main into the trial, compares it with the checked commit, runs the short checks and moves main forward.
- Non-goals: Merging without a long check; choosing pull requests; a merge commit on GitHub; any use by another agent than the maintainer session.
- Done when: the criteria below hold.

## Context
Every batch today needs about ten steps by hand: merge main into the trial, list what changed since the checked commit, run `loosened.py signs` with the copy on main, `docs_check.py`, `check_spelling.py`, the changelog check, look for long dashes, fast-forward, push main and `wip/main`, compare both. `join-prs.py` comes before it and `settle-prs.py` after it. Use the shared helpers of these tools.

## Acceptance criteria
- [ ] 1. The preview changes nothing and lists each step as done, next or later.
- [ ] 2. It stops before main moves when a file outside `docs/work/` and `docs/reports/` changed since the checked commit, when a sign of a loosened check is found, when a short check is red, or when main moved. One case each in a throwaway repository.
- [ ] 3. The judge for loosened checks is the copy on main, never the one in the batch. A case with a batch that changes the judge shows it.
- [ ] 4. An interrupted run goes on with the next step, and a second run changes nothing.
- [ ] 5. Pushes are fast-forward for main and with a lease for `wip/main`. No other branch or tag is touched.
- [ ] 6. The last line gives the exact `settle-prs.py` command with the draft file.

## Constraints
- Files: `scripts/land-batch.py`, `scripts/test_land_batch.py`, `scripts/plugin-tests.json`
- Shared: `changelog.d/**`, `docs/references/**`

## Outcome

2027-01-01 · lane: full L2 · verdict: closed by reason (T-1644: Read in full and checked on the Mac. One test was repaired in the batch: the Python of Apple writes its cache under HOME. Commit a445baaffabeb0ae55089614d12415671653483f is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
