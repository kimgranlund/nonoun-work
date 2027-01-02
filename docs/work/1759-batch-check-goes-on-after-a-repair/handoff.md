---
id: T-1759
issue: 1525
title: "The long check of a joined batch goes on after a repair, without repeating what is green"
type: feature        # feature | bug | chore | spike | idea
status: ready     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-02
---

## Goal
One red test in a batch costs minutes, not another 50.

## Intent
- Do: Let `scripts/release-check-local.py --changed BASE` continue after a repair commit: take over green jobs that the repair does not touch, run the failed and the affected ones, and do the same for the design gate. Print the usual batch report, so that `scripts/land-batch.py` can accept it.
- Non-goals: Accepting a report with a job that no run has passed; changing what a release needs; running fewer jobs for a first check.
- Done when: the criteria below hold.

## Context
On 2 January one batch ran its check of 48 minutes four times. Twice a single cause had to be repaired, in files that few jobs read. `check.sh --changed BASE --rerun` takes over green jobs, and `--resume` does it for a release (T-1502, T-1619), but a batch has no such way: `release-check-local.py --changed` always runs all, and the landing accepts only its three report lines. A run that was stopped kept nothing either: the next `--rerun` printed `0 jobs taken over, 232 to run`, although 218 had passed. Put one short entry under "Change list entry" in the pull request when the guidance file of the plugin is outside your files. Name the exact command of a new test in the pull request when its list stands outside your files, and the maintainer adds it when joining.

## Acceptance criteria
- [ ] 1. After one red job and a repair, the second run executes that job and those the repair selects, and no other. A test counts them.
- [ ] 2. A green job whose inputs the repair changed runs again. A test is red without that rule.
- [ ] 3. A run that was stopped half way keeps the jobs that had passed.
- [ ] 4. The design gate takes over its green checks by the same rule, or runs whole, and the report says which.
- [ ] 5. `land-batch.py` refuses a report in which a job was neither run nor taken over for the checked commit, and one whose base differs.
- [ ] 6. The report names how many jobs were taken over.

## Constraints
- Files: `scripts/release-check-local.py`, `plugins/sdlc/scripts/check.sh`, `scripts/check-design.sh`, `scripts/land-batch.py`, `scripts/test_land_batch.py`, `docs/references/release.md`
- Shared: `changelog.d/**`
