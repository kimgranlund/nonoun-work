---
id: T-1555
issue: 1111
title: "repository: the long check of a batch is one command in the repository"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
Anybody who maintains this repository can run the long check of a joined batch the same way, and its result says what it covered.

## Intent
- Do: Give `scripts/release-check-local.py` a mode for a batch: the jobs that the change selects, then the design check with the browser checks of the changed skills, with the same preparation of Python and Node as a release.
- Non-goals: A change of the check for a release or of what a job tests; a new way to select jobs; a run on GitHub.
- Done when: the criteria below hold.

## Context
The check of a batch is a private shell script on one machine today. It runs `check.sh --changed main` and `check-design.sh --changed main`, one after the other, through `gate_lock.py run --need compute_units=6 --nice`. It borrows the Python preparation of `release-check-local.py` by importing the file, and sets `DESIGN_PLAYWRIGHT` and the folder of Node 22 itself. T-1497 (#994) made the selected jobs run in full.

## Acceptance criteria
- [ ] 1. `--changed <base>` runs both parts in this order and starts the second one also when the first is red. The exit status is 0 only when both are green.
- [ ] 2. It refuses a workspace with changes, a wrong Node version and a base that is no ancestor, with the reason. One case for each.
- [ ] 3. The last lines say the commit, the base, the number of jobs and design checks, the time of each part, and every red line. A part that did not run is named as not run, never as green.
- [ ] 4. `--changed` together with an option that belongs only to a release is refused with the reason.
- [ ] 5. The run for a release behaves as before: its cases pass unchanged.
- [ ] 6. The section on joining in the maintainer guide and the last lines of `scripts/join-prs.py` name this command in place of the two single ones. The cases belong to the `selftest` in the file.

## Constraints
- Files: `scripts/release-check-local.py`, `scripts/join-prs.py`, `docs/references/release.md`, `docs/references/maintainer-guide.md`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1555: Read in full and used for the long check of batch 5 itself. Commit c9c255889ea2bcdcacfcb90af157ce0f79cda375 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
