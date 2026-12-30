---
id: T-1505
issue: 1009
title: "repository: a release check that is green at once ends like a continued one"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
claimed_by: codex 2026-12-30
---

## Goal
The usual release, green on the first try, runs with one command and gives the lines that fill its report.

## Intent
- Do: one command of `scripts/release-check-local.py` for the first run and for the run after a repair.
- Non-goals: a looser rule for when a release is green, a change of what the three checks run.
- Done when: the criteria below hold.

## Context
`--resume` (T-1502, #1003) runs the rest, the design gate and the browser suite, and prints the three `release report:` lines. `scripts/fill-release-report.py` (T-1503, #1007) needs these lines. A first run knows only the full check and the design gate and prints no such lines. `--resume` after a green full check gets "nothing to rerun" from `check.sh --rerun`, which has no number of jobs.

## Acceptance criteria
- [ ] 1. With the Playwright project and the results folders the first run goes through the full check, the design gate and the browser suite, and ends with the three lines. After a red full check it stops there, as today.
- [ ] 2. `--resume` with a full record that is green for the current tree goes on with the design gate and reports the jobs of the record. A case with the real answer of `check.sh --rerun` for this state.
- [ ] 3. After a red design gate or browser suite `--resume` repeats no full check that is still valid for the tree.
- [ ] 4. `docs/references/release.md` names one command for the first run and one for the run after a repair. Steps 10 to 12 have no manual route for the usual case.
- [ ] 5. The cases use stand-ins for the three checks, as today.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `scripts/release-check-local.py`, `docs/references/release.md`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1505: Read at this commit, no finding. The joined checks of all 20 changes passed: 168 jobs, the design gate and the browser checks of the changed skills. Commit 50c09095c80b3bfbb800e150fe688dd150f64ded is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
