---
id: T-1660
issue: 1318
title: "repository: the handover check finds tests that would be red only on a Mac"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-01
---

## Goal
A test that passes on Linux and fails on a Mac is found before the pull request.

## Intent
- Do: Let `check-handover.py` run the changed tests once more in a setting that behaves like a Mac where the two differ, as far as Linux can imitate it.
- Non-goals: A real Mac; a slower default for a change without tests; rules about style.
- Done when: the criteria below hold.

## Context
On 1 January two of four new tests were red on the Mac only. In #1311 the Python of Apple writes its cache under `HOME/Library/Caches`, so a comparison of all files under `HOME` changed. In #1313 `mktemp -d` ignored `TMPDIR`, so the test looked in the wrong folder. Each cost a repair while joining. Start after both are on main.

## Acceptance criteria
- [ ] 1. With the tests as they stood at the heads of #1311 (a445baaff) and #1313 (a40a9e3be) the check is red and names the cause. With the repaired tests on main it is green.
- [ ] 2. The imitation is a small folder of commands and variables in one place. Each entry names the difference and the pull request that showed it.
- [ ] 3. It runs only for changed tests and adds less than the time of these tests once more.
- [ ] 4. The output says plainly that this is no proof for a Mac.

## Constraints
- Files: `scripts/check-handover.py`, `scripts/test_check_handover.py`, `docs/references/**`
- Shared: `changelog.d/**`

## Outcome

2027-01-01 · lane: full L2 · verdict: closed by reason (T-1660: The long check is green on a Mac. The five new tests run only on Linux, which the maintainer's rule approved, and the release check there will run them. Commit 13f20c0c2dd87814fa577b8b76408f9989ecdd3d is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
