---
id: T-1606
issue: 1211
title: "repository: a release says before the Linux check what must be on main"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
The Linux check covers the release the first time.

## Intent
- Do: Let the release script find changes that the Linux check would miss, before anyone starts it, and add your own Linux run as the step before it.
- Non-goals: A longer list of permitted changes after the Linux check; a start of any run by a script; a change to the tag step.
- Done when: the criteria below hold.

## Context
For 1.0.100 the line `plugin_min:` in `.sdlc/config` was raised on the release branch, as step 2 of `docs/references/release.md` allows. The Linux check runs on main and did not contain it. `fill-release-report.py` refused the report at the very end, which was right, and cost one more run on each side. Two earlier runs had failed on faults that your machine can also see: T-1596 (#1197) showed that it can run the whole fast check in 25 minutes.

## Acceptance criteria
- [ ] 1. A read-only option of `scripts/prepare-release.py` tells whether the settings on main are ready for the version to come, and names the line to change there. Without it the script refuses the raise on a release branch when main does not have it, and says why.
- [ ] 2. It uses the rule of `fill-release-report.py` for permitted changes. The rule stands in one place.
- [ ] 3. `docs/references/release.md` has the order: settings on main, then a full Linux run by codex on that commit, then the check on GitHub. It says what codex reports: the commit, the failed jobs and those that belong to its machine.
- [ ] 4. The codex run replaces neither the check on GitHub nor the local one. The guide says so.
- [ ] 5. For each new rule a case is red without it.

## Constraints
- Files: `scripts/prepare-release.py`, `scripts/test_prepare_release.py`, `scripts/fill-release-report.py`, `docs/references/release.md`
- Shared: `changelog.d/**`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1606: Read in full. --check-settings reports a setting that the Linux check has not seen, which is the gap 1.0.100 hit. Commit 6fb6406585fdce6c597014fea5bffd91087761ad is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
