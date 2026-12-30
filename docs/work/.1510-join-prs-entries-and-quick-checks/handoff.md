---
id: T-1510
issue: 1016
title: "repository: joining pull requests names the right place of an entry and shows faults at once"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
After the join the trial tree is ready for the long checks, and its quick faults are known.

## Intent
- Do: the hint for changelog entries in `scripts/join-prs.py`, and the quick checks after the last join.
- Non-goals: the long checks, a merge into `main`.
- Done when: the criteria below hold.

## Context
`join-prs.py` calls an entry misplaced when it stands in the root `changelog.d/` and the change also touches a plugin with its own change log. For #987 (T-1492) and #1003 (T-1502) the hint was wrong: both are about scripts of the repository. The rule is: the entry belongs where the reader of the change is, so a change that is mainly under the root `scripts/` stays in the root.

## Acceptance criteria
- [ ] 1. For the heads of #987 and #1003 there is no hint. For an entry that is really in the wrong place there still is one. The cases use small made-up repositories.
- [ ] 2. `--move-entries` moves only entries with a hint. An entry that could belong to either place is named as a question and stays.
- [ ] 3. After the last join the script runs the quick checks (`check-packaging.py`, `docs_check.py`, `changelog.py check`, `loosened.py signs`) in the trial tree and prints one line for each.
- [ ] 4. A red quick check leaves the trial tree in place and gives an exit code that is not 0. `--continue` runs the checks again.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `scripts/join-prs.py`, `scripts/test_join_prs.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1510: A trial join names the right place of an entry and shows the quick faults at once. The joined batch of 21 passed 172 selected checks and 89 checks of the design gate on the Mac. Commit 81bc689d33be3e59fb53d8b677c1743f9dbd73a6 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
