---
id: T-1460
issue: 917
title: "sdlc: a command that could not run is no proof of a red check"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
---

## Goal
A criterion counts as red before the change only when its own check ran and failed.

## Intent
- Do: tell a missing command and a shell syntax error from a check that failed, and show this in the plan review.
- Non-goals: a full shell parser; a change to what counts as green.
- Done when: the criteria below hold.

## Context
`red_first` in `plugins/sdlc/scripts/steps.py` runs the spans of a criterion on the base and records `red` for an exit code other than 0. Three gaps, found by checkers and confirmed on 2026-12-30 (rows 2233, 2234 and 2235 of `docs/reports/2026-12-30-open-notes-sdlc.md`): `./no-such-command.sh; false` is `red`, because the last exit code hides the 127; `if then fi` exits 2 and is `red`, although nothing ran; `red_at_base` drops what `red_first` refuses, so the plan review does not name a span that cannot run.

## Acceptance criteria
- [ ] 1. `./no-such-command.sh; false` and `./no-such-command.sh && : || exit 1` are refused with the name of the missing command. A case for each is red with the code of today.
- [ ] 2. A span that the shell cannot parse is refused as not run, with the message of the shell.
- [ ] 3. A script that itself exits 2 or 127 as its result, and a script that prints "not found" as ordinary output, still counts as red. A case holds each.
- [ ] 4. The plan review names every span that cannot run, with the reason, and its exit code says so.
- [ ] 5. The report lists the criteria of the last 30 closed tickets whose spans would be judged differently, with the reason for each, or says that there is none.
- [ ] 6. The checkpoint writer in `plugins/sdlc/scripts/redck.py` records the same result as `red_first` for every case above, from one shared rule.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/steps.py`, `plugins/sdlc/scripts/redck.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L2 · verdict: closed by reason (Built by codex in PR #924, checked by nonoun-author at 3afe10d8c, merged with c70ee9019. Read in full, the risky parts tried.) · verifier: none · base: none
- Changed: see commits
- Commits: none
