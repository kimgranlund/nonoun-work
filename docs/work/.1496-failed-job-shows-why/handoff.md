---
id: T-1496
issue: 989
title: "sdlc: a check run shows why a job failed while the others still run"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
Whoever waits for a check run can read the output of a failed job as soon as the job has ended.

## Intent
- Do: the runner behind `check.sh` keeps the output of a failed job where it can be read at once, and names the place in the line that reports the failure.
- Non-goals: a stop of the run at the first failure, a change of the order or number of jobs, the whole output of green jobs in the terminal.
- Done when: the criteria below hold.

## Context
In the release check of 1.0.98 the line `FAIL: ticket_issues-3 (exit 1, 1685s)` came after 28 minutes and its reason after 42, because `check_pool.py` prints the outputs when all jobs are done. The reason was one line: "mutant site found 0 times in tickets.py, want 1".

## Acceptance criteria
- [ ] 1. The line of a failed job is followed at once by up to ten lines that say why, chosen from its output, and by the path of the whole output.
- [ ] 2. The path stays readable until the next run in the same checkout, also when the run is stopped. Nothing of it is seen by Git.
- [ ] 3. The outputs at the end of the run stay as they are, so a program that reads them today still can.
- [ ] 4. A case with one job that fails early and one that runs longer shows that the reason is there before the second one ends. Without the change it is red.
- [ ] 5. A job without any output says so.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/check_pool.py`, `plugins/sdlc/scripts/check.sh`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1496: Read at this commit, no finding. The joined checks of all 20 changes passed: 168 jobs, the design gate and the browser checks of the changed skills. Commit beaf46e79d4b6174eb8992051a0b9c101a209f70 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
