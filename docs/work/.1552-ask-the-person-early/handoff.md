---
id: T-1552
issue: 1105
title: "sdlc: a yes that only the person can give is asked for as soon as the builder is done"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A ticket does not wait for hours at its end for a question that was known at its start.

## Intent
- Do: Name every acceptance criterion that waits for the person when the lane opens and again when the builder's result is recorded, with the list the person has to judge.
- Non-goals: A yes given by anybody else than the person; landing or closing before that yes; a new kind of approval.
- Done when: the criteria below hold.

## Context
Learning 73 of the release page: T-1358 passed its check on 2026-12-29 at 00:52 and could close only when the maintainer agreed to its list of untested points. The answer came at 05:18, and the last ticket of the release could not start before. The list stood in the builder's report hours earlier. A criterion can already end in `[owner: maintainer]` (`steps.py`, `plan_check.py`), and `task_paths.py waits` lists open questions for `/sdlc:ask`.

## Acceptance criteria
- [ ] 1. Opening a lane for a ticket with an open criterion `[owner: maintainer]` prints that criterion and says that the person will be asked. A ticket without one prints nothing new.
- [ ] 2. Recording the builder's result prints the question for each such criterion, with the place in the report where the list stands. When the report has no such list it says so. One case for each.
- [ ] 3. From then on `task_paths.py waits` holds the question in the part for the person, with the version it is about, until the answer stands in the ticket. A new version of the work makes an old answer count as not given, as today.
- [ ] 4. A ticket that waits only for the person says so in `/sdlc:board`, not that it is being built or checked.
- [ ] 5. The guides of the factory and of hybrid mode say in one sentence each that this question is asked at once and does not wait for the check. The guides stay within their size limits, and the roles for both hosts are generated again.

## Constraints
- Files: `plugins/sdlc/scripts/dispatch.py`, `plugins/sdlc/scripts/lanes.py`, `plugins/sdlc/scripts/task_paths.py`, `plugins/sdlc/scripts/board.py`, `plugins/sdlc/agents/factory.md`, `plugins/sdlc/agents/hybrid.md`, `plugins/sdlc/adapters/codex/**`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1552: Read in full and tested in batch 5. A question only the person can answer comes as soon as the builder is done. Commit 673d6741ae674c0a8a1b2e8329233a1d3d5408f2 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
