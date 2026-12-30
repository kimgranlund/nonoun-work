---
id: T-1453
issue: 903
title: "sdlc: a stopped landing names the job that failed"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
When the checks of a landing are red, its message names the job that failed and a line from that job.

## Intent
- Do: take the line from the output of a failed job.
- Non-goals: other checks; a new form for the log.
- Done when: the criteria below hold.

## Context
A stopped landing quotes one line of its log, chosen by `gate_fail_line` in `plugins/sdlc/scripts/fanout.py` and printed by `plugins/sdlc/scripts/lane_landing.py`. Many selftests print a line with `FAIL` on purpose, to show that a broken copy goes red. On 2026-12-29 a landing stopped for one job and quoted such a line from another job that was fine. The reader then looks in the wrong place. `check_pool.py` prints `== <job>: FAIL` before the output of a failed job.

## Acceptance criteria
- [ ] 1. A log with a fine job that prints a `FAIL` line and a failed job after it gives the name of the failed job and a line of its output. The case is red with the code of today.
- [ ] 2. With several failed jobs the message names each of them once.
- [ ] 3. A log without the form of `check_pool.py`, for example from the checks of another project, gives the same line as before.
- [ ] 4. A red check whose log has no such line at all still gives a message with the path of the log.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/fanout.py`, `plugins/sdlc/scripts/lane_landing.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Built by codex in PR #911, checked by nonoun-author at 7f156ae44, merged with 1cd7423d6. Read in full. No 90 minutes of shards needed from you: I run the fanout tests here.) · verifier: none · base: none
- Changed: see commits
- Commits: none
