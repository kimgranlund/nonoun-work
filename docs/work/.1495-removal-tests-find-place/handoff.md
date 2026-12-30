---
id: T-1495
issue: 988
title: "sdlc: a landing sees in seconds that a removal test no longer finds its place"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
A changed line that a removal test looks for turns the fast check red at the landing, not the full check at the release.

## Intent
- Do: a fast job that only looks whether the text of every removal test stands exactly once in its file.
- Non-goals: a run of the removal tests at a landing, a change of what they remove, a rule for tests outside `plugins/sdlc/scripts/`.
- Done when: the criteria below hold.

## Context
T-1469 changed two lines in `tickets.py`. Two entries of `LABEL_MUTANTS` in `ticket_issues.py` still looked for the old text ("mutant site found 0 times in tickets.py, want 1"). The parts `ticket_issues-3` and `ticket_issues-6` belong to the full check only, so the landing gate and the Linux check (`check.sh --fast`) were green, and the release check of 1.0.98 was red after 42 minutes. Counting the text of all 92 entries takes less than a second.

## Acceptance criteria
- [ ] 1. The job covers every table of removal tests in `plugins/sdlc/scripts/` that names a file and a text to replace. The report lists the tables it found and names any that it cannot cover, with the reason.
- [ ] 2. A case changes a line that an entry looks for, in a scratch copy, and the job is red. It names the entry, the file and the number of places found.
- [ ] 3. A new table of this kind that the job does not know is found by a check, not by memory.
- [ ] 4. The job runs in `check.sh --fast` and for a change of any file that a table names. It takes less than ten seconds.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/check.sh`, `plugins/sdlc/scripts/check_select.py`, `plugins/sdlc/scripts/ticket_issues.py`, a new script beside them
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1495: Read at this commit, no finding. The joined checks of all 20 changes passed: 168 jobs, the design gate and the browser checks of the changed skills. Commit 7d1e3cf4115dd2f44a935ea283baf6e5366eb9d9 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
