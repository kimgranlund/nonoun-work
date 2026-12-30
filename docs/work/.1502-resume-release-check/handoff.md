---
id: T-1502
issue: 1001
title: "repository: the local release check continues after a repair"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
claimed_by: codex 2026-12-30
---

## Goal
After a repair one command finishes the release check, and nothing that is still valid runs twice.

## Intent
- Do: an option of `scripts/release-check-local.py` that reruns the failed and affected jobs, then the design gate and the browser suite.
- Non-goals: a second list of what to run, a tag, a push, a looser rule for when a release is green.
- Done when: the criteria below hold.

## Context
The release check of 1.0.98 was red after 42 minutes with 2 of 165 jobs. `check.sh --rerun` then ran 19 jobs. `release-check-local.py` knows no rerun and no browser suite, so the maintainer joined the steps by hand with a private script. `docs/references/release.md` says when a release is green after a rerun: the run record has the tier `full` and shows every job as ok for the release tree.

## Acceptance criteria
- [ ] 1. One option continues: it runs `check.sh --rerun`, then the whole design gate, then `check-design-browser.sh` with a results folder and an earlier folder to reuse. It takes the Playwright project as an argument.
- [ ] 2. It refuses with a reason when there is no run record of the tier `full`, when tracked files are changed, and when the record after the rerun does not cover every job for the current tree. A case for each.
- [ ] 3. It stops at the first red step with its exit code. The last lines give the result, jobs or checks, seconds and commit for each step, in a form that fits the table of the release report.
- [ ] 4. `docs/references/release.md` names the command in place of the separate steps.
- [ ] 5. The cases use stand-ins for the three checks. No real check runs in the test.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `scripts/release-check-local.py`, `docs/references/release.md`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1502: Read at this commit, no finding. The joined checks of all 20 changes passed: 168 jobs, the design gate and the browser checks of the changed skills. Commit 24b80bce1d4ac8be6c1fac55f4c8776a1bd33e50 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
