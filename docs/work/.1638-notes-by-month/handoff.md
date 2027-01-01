---
id: T-1638
issue: 1281
title: "sdlc: the notes of finished tickets stand in files by month"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
The notes stay quick to read and to change in a project that finishes many tickets, and no reader misses an older entry.

## Intent
- Do: Let the writers add to a file for the present month, and let every reader go through the files of all months, by one shared way to find them.
- Non-goals: A change to what an entry says; removing entries; the private notes of a run; other records.
- Done when: the criteria below hold.

## Context
Found in #1279: `docs/work/NOTES.md` here has 2,724 lines and 438 entries, and 2,624 lines are from December alone. Moving old months without changing the readers hides them: a trial of two months gave 0 digest entries instead of 23. Writers: `tickets.py`, `plan_done.py`, `promote.py`. Readers: `tickets.py`, `task_paths.py`, `fleet_status.py`, `digest.py`, `proposals.py`, and perhaps `plan_check.py`, `steps.py`, `dispatch.py` and `gate_receipt.py`. `roots.py` holds the name today. A project that has one notes file must work unchanged until it is moved. The entries of this repository are not moved in this ticket, because landings on main add to them every day: the maintainer runs the command.

## Acceptance criteria
- [ ] 1. One function finds the notes files and the one to write to. Every writer and reader uses it; the pull request lists each with its line.
- [ ] 2. A project with the single file works as before, in each layout that `roots.py` knows. One case each.
- [ ] 3. One command moves the single file into months, previews first and loses nothing: the entries and bullets before and after are equal, and a second run changes nothing. An entry without a date stays in the newest file.
- [ ] 4. After the move the digest for two older months gives the same entries as before it, and so do the open follow-ups, the waiting questions and the proposals. One case each.
- [ ] 5. Two lanes that add an entry at the same time in different months do not conflict, and in the same month no more than today.
- [ ] 6. `docs_check.py` knows the files by month and still reports a stray file beside them.
- [ ] 7. The command is tried on a copy of the notes of this repository and the pull request shows the counts only.

## Constraints
- Files: `plugins/sdlc/scripts/roots.py`, `plugins/sdlc/scripts/tickets.py`, `plugins/sdlc/scripts/task_paths.py`, `plugins/sdlc/scripts/fleet_status.py`, `plugins/sdlc/scripts/digest.py`, `plugins/sdlc/scripts/proposals.py`, `plugins/sdlc/scripts/plan_done.py`, `plugins/sdlc/scripts/promote.py`, `plugins/sdlc/scripts/plan_check.py`, `plugins/sdlc/scripts/docs_check.py`
- Shared: `changelog.d/**`, `plugins/sdlc/references/**`

## Outcome

2027-01-01 · lane: full L3 · verdict: closed by reason (T-1638: The long check is green, and a trial on this project's own notes moved 438 entries into three monthly files without losing a line. Commit 323d872b7b9e75fac71491f78cd16cb692eb8fe7 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
