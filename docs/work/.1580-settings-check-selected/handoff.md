---
id: T-1580
issue: 1156
title: "sdlc: a change to a script starts the settings check that reads it"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A run with `--changed` finds a fault that the full check would find in the readers of the project settings.

## Intent
- Do: Let `check.sh --changed` select the job `settings_check` when a script or hook changes that this job reads or runs.
- Non-goals: A faster `settings_check`, changes to what it checks, other jobs.
- Done when: the criteria below hold.

## Context
PR #1140 made `settings_check` red through a change in `onboard.py`. After the repair, `check.sh --changed` with only `onboard.py` in the change selected eight jobs and left out `settings_check`, so it had to be started by hand. The job reads every Python and shell file of the plugin for the path of the settings file, and runs the commands in its lists CASES and READERS.

## Acceptance criteria
- [ ] 1. The report shows the selected jobs today for a change of only `plugins/sdlc/scripts/onboard.py`, and after the change.
- [ ] 2. A change to a file that `settings_check` reads or runs selects it. A change to a document, a changelog entry or a file of another plugin does not.
- [ ] 3. The list is taken from what `settings_check` itself uses and is not a second list by hand, or the report says why that is not possible and a case fails when the two differ.
- [ ] 4. The time that this adds to a run with `--changed` is given in seconds, with the load of the machine. If it is more than two minutes, the report says for which common changes it is paid.
- [ ] 5. The new cases in the test of `check_select.py` are red without the change.

## Constraints
- Files: `plugins/sdlc/scripts/check_select.py`, `plugins/sdlc/scripts/check.sh`, `plugins/sdlc/scripts/settings_check.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-31 · lane: full L1 · verdict: closed by reason (T-1580: Read in full; the scan and the selection now share one rule, so they cannot differ. The added minutes are accepted, and T-1568 makes that job faster. Commit ec6377cda6239370bfab39540b63d2e13004bc31 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
