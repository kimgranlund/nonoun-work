---
id: T-1747
issue: 1500
title: "sdlc and dev-tools: looking for a program on a port does not wait for a sleeping network drive"
type: bug             # feature | bug | chore | spike | idea
status: ready     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-02
---

## Goal
A check that looks for running programs answers in seconds, also when a network drive does not.

## Intent
- Do: Look at every remaining call of `lsof`, and keep it from waiting for a drive, without losing an answer on Linux.
- Non-goals: Another way to find programs; ending a program; a longer time limit.
- Done when: the criteria below hold.

## Context
On a Mac with a network drive whose computer sleeps, plain `lsof` waited up to 21 seconds and made two tests red by chance. With `-b` and `-w` it did not wait. One call is repaired that way: the search for programs in a folder in `plugins/sdlc/scripts/lane_closing.py`. These remain: `port_line` in the same file, the note for a stopped landing in `plugins/sdlc/scripts/lane_landing.py`, `plugins/sdlc/scripts/fleet_doctor.py`, `sweep.py` and `owned_servers.py` of `port-zombie-sweep`, and `start-bridge.sh` of the Figma connector. On Linux `-b` can leave out names, and that is not checked yet. A wrong "nobody uses it" is worse than a slow answer. Put one short entry under "Change list entry" in the pull request when the guidance file of the plugin is outside your files. Name the exact command of a new test in the pull request when its list stands outside your files, and the maintainer adds it when joining.

## Acceptance criteria
- [ ] 1. A table lists each call, what it asks, and what `-b -w` changes in its answer on Linux, with the output of a real run for both.
- [ ] 2. Where an answer would get lost on Linux the call stays as it is there, and the code says why in one line.
- [ ] 3. A test with a program in place of `lsof` that waits unless `-b` is given is red today for each changed call.
- [ ] 4. The repaired folder search is checked on Linux too: it still finds a program that has the folder as its working folder. If not, this is the first thing to repair.

## Constraints
- Files: `plugins/sdlc/scripts/lane_closing.py`, `plugins/sdlc/scripts/lane_landing.py`, `plugins/sdlc/scripts/fleet_doctor.py`, `plugins/dev-tools/skills/port-zombie-sweep/**`, `plugins/design/skills/make-figma-agent-connector/scripts/**`, `scripts/test_process_groups.py`
- Shared: `changelog.d/**`, `plugins/design/changelog.d/**`
