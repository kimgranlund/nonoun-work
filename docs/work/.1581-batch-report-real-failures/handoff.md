---
id: T-1581
issue: 1157
title: "repository: the end of the long check shows only what really failed"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A person who reads the end of the long check sees at once which job failed and why.

## Intent
- Do: Repair the summary of `scripts/release-check-local.py` so that it lists failed jobs with their own lines and nothing from jobs that passed.
- Non-goals: Another format of `check.sh`, fewer lines in the full log, changes to tests that show an expected failure.
- Done when: the criteria below hold.

## Context
In the check of the last batch two of 154 jobs were red, `check.py` and `settings_check`. The summary after the lines `batch report:` also listed twelve lines that begin with `FAIL: group 'leads'` or similar. They come from a brand test that passed, because it shows that its rule refuses bad input. This has cost time in several releases.

## Acceptance criteria
- [ ] 1. With one red job and one green job that prints `FAIL:` lines on purpose, the summary names only the red job and the lines of its own output.
- [ ] 2. With two red jobs, both are named with their lines, and the count agrees with the last line of `check.sh`.
- [ ] 3. With no red job the summary holds no line that begins with `FAIL`.
- [ ] 4. A failure of the design gate and a check that stops before it starts its jobs are still named with their reason.
- [ ] 5. The exit status and the lines `batch report:` stay as they are, because `scripts/join-prs.py` and `scripts/fill-release-report.py` may read them. The report says who reads them.
- [ ] 6. Each case is in the script's own test and is red without the repair.

## Constraints
- Files: `scripts/release-check-local.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1581: Read in full; the long check of this batch ran with it and its summary had only the three result lines, although passing jobs print expected failures. Commit 7657855c89d98825ff5d81a707b090dc70e5c39a is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
