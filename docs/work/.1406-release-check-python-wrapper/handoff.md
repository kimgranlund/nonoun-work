---
id: T-1406
issue: 797
title: "repository: release-check-local gives tests a Python that cannot start a stand-in"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-28
---

## Goal
A test that starts a stand-in program works the same under `scripts/release-check-local.py` as it does alone.

## Repro
1. On macOS, a test writes a file whose first line is `#!` plus `sys.executable` and starts it.
2. Run that test through `scripts/release-check-local.py`.

## Expected
The stand-in starts, as it does without the wrapper.

## Actual
`sys.executable` is then a shell script, and macOS does not start a program whose first line names another script. Two jobs of release 1.0.93 failed this way: `dev-tools-find-input-requests` and `ticket_issues`. Both tests were repaired one by one.

## Context
`scripts/release-check-local.py`. Suspected fix (a guess): set the Python option through the environment, so that no wrapper is needed.

## Acceptance criteria
- [ ] 1. Under the wrapper a stand-in with such a first line starts on macOS. The case fails before the fix.
- [ ] 2. Python still writes `__pycache__` beside the scripts there, as on Linux, and a case shows it.
- [ ] 3. The existing cases of `scripts/release-check-local.py` stay green.

## Constraints
- Files: `scripts/release-check-local.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Pull request #828, commit c5b406674, passed the independent check named there, and is on main in b70f5e2ce. The merged tree passed 134 fast and 29 design checks.) · verifier: none · base: none
- Changed: see commits
- Commits: none
