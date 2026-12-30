---
id: T-1503
issue: 1004
title: "repository: one command puts the check results into the release report"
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
The table of a release report holds exactly what the checks printed, and nobody copies numbers by hand.

## Intent
- Do: a script that fills the rows of `## Verification` from the output of the checks and commits them on the release branch.
- Non-goals: a tag, a push, a decision whether a release may go out, running a check.
- Done when: the criteria below hold.

## Context
For 1.0.98 a private script wrote six rows by hand: jobs, seconds and commits from three files, and the Linux run from GitHub. T-1502 (#1003) prints lines that start with `release report:`. `scripts/prepare-release.py` writes the table with `PENDING` rows. Two rows stay open until the tag is out: the read-back and the release CI, which `scripts/read-release-back.py` prints.

## Acceptance criteria
- [ ] 1. The script reads the saved output of the release check and the number of a GitHub run, and fills each `PENDING` row that it has a result for. By default it only shows the change. `--write` changes the file, and a commit stays with the person who runs it.
- [ ] 2. It refuses with a reason: a result for another commit than the release tree, a run that failed or that ran on a commit outside the release, and a red or incomplete check. A case for each.
- [ ] 3. For the Linux run it says when files other than versions, change histories, generated agent files, reports and ticket records changed after its commit, and refuses then.
- [ ] 4. After the tag the same command fills the last two rows from the output of `read-release-back.py`.
- [ ] 5. It fails when a row of the table has no rule, so a new row in `prepare-release.py` is noticed.
- [ ] 6. The cases use saved outputs and a stand-in for `gh`. `docs/references/release.md` names the command.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: a new script `scripts/fill-release-report.py` with its test, `docs/references/release.md`, `plugins/sdlc/scripts/check.sh` (one job line)
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1503: Read at this commit, no finding. The joined checks of all 20 changes passed: 168 jobs, the design gate and the browser checks of the changed skills. Commit 0c3b439bbb2388fb97cb7eeb3a255bfe74d4bd97 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
