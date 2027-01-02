---
id: T-1761
issue: 1529
title: "sdlc: on plain Windows every command stops with one clear line that names WSL 2"
type: feature        # feature | bug | chore | spike | idea
status: ready     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-02
---

## Goal
A person on Windows learns in the first minute that the work belongs into WSL 2, not after a traceback.

## Intent
- Do: Say in the README and the setup guide that on Windows only WSL 2 is supported, and how to start there: agent, Git, Python and checkout all inside Linux. On plain Windows let the entry commands stop before they write anything or ask a question, with one line that says so.
- Non-goals: Making any command work on plain Windows; installers; a change for macOS or Linux.
- Done when: the criteria below hold.

## Context
The owner decided this on 2 January 2027 after the report `docs/reports/2027-01-sdlc-on-windows.md` (T-1654). Today `onboard.py` ends in an error about `signal.SIGHUP` and `tickets.py` in one about `fcntl`. No Windows machine is available, so nothing here is tried on one. Text and messages must not claim more than that. Put one short entry under "Change list entry" in the pull request when the guidance file of the plugin is outside your files. Name the exact command of a new test in the pull request when its list stands outside your files, and the maintainer adds it when joining. Files that a generator of this repository writes are in scope when your change makes them stale.

## Acceptance criteria
- [ ] 1. With `sys.platform` set to `win32` and `fcntl` missing, each command that a person or a skill starts directly prints the one line and exits with 2. The PR lists the commands. No traceback, no file written.
- [ ] 2. The check stands in one place, and Python loads it before the first import that Windows lacks.
- [ ] 3. The README and the setup guide name WSL 2, the steps to start, and that it has not been tried on a real machine.
- [ ] 4. macOS, Linux and WSL 2 behave as before, and a test that plays WSL 2 shows it.
- [ ] 5. A test is red on the commands of today.

## Constraints
- Files: `README.md`, `plugins/sdlc/skills/onboard/**`, `plugins/sdlc/scripts/onboard.py`, `plugins/sdlc/scripts/tickets.py`, `plugins/sdlc/scripts/*.py`
- Shared: `changelog.d/**`
