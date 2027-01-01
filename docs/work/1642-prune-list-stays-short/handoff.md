---
id: T-1642
issue: 1288
title: "sdlc: the list of finished agents to stop stays short"
type: bug             # feature | bug | chore | spike | idea
status: ready     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
The list shows what still has to be stopped, so somebody reads it.

## Intent
- Do: Let entries leave the list when nothing can be left to stop, and print the rest in a short form.
- Non-goals: Stopping agents by itself; a change to what is recorded about a run.
- Done when: the criteria below hold.

## Context
In this repository `dispatch.py prune` prints 913 lines. They are 913 entries, the oldest from 26 November, and nearly all belong to tickets that are closed. Nobody reads such a list, so a new entry is missed. `--forget-stale` exists for other sessions only.

## Acceptance criteria
- [ ] 1. An entry of a closed ticket, or of a session that has ended, leaves the list by a rule that the help text states. One case for each.
- [ ] 2. An entry whose agent may still run never leaves by itself. A case shows it.
- [ ] 3. Above 20 entries the output starts with the newest and ends with one line that counts the rest and names the command for all.
- [ ] 4. An old file with hundreds of entries is read and cleaned without a loss of live ones. The case uses a made-up file.
- [ ] 5. The commands that `dispatch.py advance` and `record` print stay the same.

## Constraints
- Files: `plugins/sdlc/scripts/dispatch.py`
- Shared: `changelog.d/**`
