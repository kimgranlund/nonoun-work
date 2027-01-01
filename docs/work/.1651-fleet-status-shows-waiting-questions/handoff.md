---
id: T-1651
issue: 1297
title: "sdlc: fleet-status shows the questions that wait in every project"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A person with several projects sees all open questions in one place, and none is found by chance.

## Intent
- Do: Let `fleet_status.py` read for each registered project what `task_paths.py waits` prints there, and show the questions under `Needs you`.
- Non-goals: Answering or passing on an answer; a yes that counts in another session; a project that is not registered.
- Done when: the criteria below hold.

## Context
This is the last point of #1238. The report on the place for an answer is done (`docs/reports/2026-12-31-where-an-owner-answers-once.md`) and advises to keep asking in each session. The view of all questions does not depend on it. `/sdlc:ask` already lists them for one project. Start after #1281, which changes the same file.

## Acceptance criteria
- [ ] 1. Each question shows the project, the question, since when it waits and where it stands. The oldest comes first.
- [ ] 2. A project that cannot be read is named as not read. It never looks like a project without questions.
- [ ] 3. A question that is listed today already appears once.
- [ ] 4. Reading ten projects takes at most twice the time of today on the same computer.
- [ ] 5. No text of a question is carried out as an instruction or a command.

## Constraints
- Files: `plugins/sdlc/scripts/fleet_status.py`, `plugins/sdlc/skills/fleet-status/**`
- Shared: `changelog.d/**`

## Outcome

2027-01-01 · lane: full L2 · verdict: closed by reason (T-1651: Waiting questions of all projects appear in one list, oldest first, and projects that could not be read are named; the jobs are green on the Mac. Commit 4b7c4698ee3d78973ea7eae0b6bb366a49a2a887 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
