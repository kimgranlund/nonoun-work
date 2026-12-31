---
id: T-1590
issue: 1179
title: "sdlc: a landing works when the ticket folder has letters such as ä in its path"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A project whose ticket folder has letters outside ASCII can land and close a ticket.

## Intent
- Do: Make the Git listings of `plugins/sdlc/scripts/fanout.py` that turn paths into files read NUL-separated names, so that Git's quoting of a path never reaches the code.
- Non-goals: Changing a project's Git settings, other scripts, a new option.
- Done when: the criteria below hold.

## Context
Found while T-1589 was built: with `work_root: docs/ärenden` and Git's default `core.quotePath`, the first landing fails in `merge_gate_close`, because `git ls-tree -r --name-only` prints a quoted path. T-1589 repaired the same fault for the ledger only.

## Acceptance criteria
- [ ] 1. A test lands and closes a ticket in a repository whose ticket folder has a letter outside ASCII, with Git's default quoting. It is red on the base, and the PR shows its message.
- [ ] 2. The PR lists each Git listing in `plugins/sdlc/scripts/fanout.py` whose output becomes a path, and says for each whether it was changed or why quoting cannot harm it.
- [ ] 3. A second case has a space in the folder's name, and the ordinary ASCII case still passes.
- [ ] 4. The new cases take under 20 seconds together on your machine, with the measured time in the PR.

## Constraints
- Files: `plugins/sdlc/scripts/fanout.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-31 · lane: full L1 · verdict: closed by reason (T-1590: A landing works in ticket folders with letters such as ä and with a space, and a job that did not run no longer supplies the reason for a silent failure. Commit cf067f2bb29b2db6c034b28f78cf92c608a350d7 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
