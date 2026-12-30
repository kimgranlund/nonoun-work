---
id: T-1551
issue: 1104
title: "sdlc: an independent check never starts on an older copy of the ticket"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A checker and the session that sends it read the same ticket text.

## Intent
- Do: Compare the ticket's `handoff.md` in the main checkout with the copy in the workspace when a check is prepared, and stop when what the checker judges differs.
- Non-goals: Copying or merging a ticket by itself; a change to what a checker does; checks without a workspace.
- Done when: the criteria below hold.

## Context
Learning 69 of the release page: on 2026-12-28 the first check of T-1384 failed a finished ticket, because the checker read the copy in the workspace and a later decision stood only in the copy on main. The newer copy was merged in and the second check passed. `dispatch.py prepare` names the handoff of the main checkout, but the workspace holds a copy of its own, and nothing compares them.

## Acceptance criteria
- [ ] 1. `dispatch.py prepare verifier` for a workspace stops when goal, intent, context, acceptance criteria, constraints or answers differ between the two copies. The message names the sections and the command that brings main into the workspace. A case shows it and fails without the rule.
- [ ] 2. A difference only in the front matter (status, claim, dates) or in the outcome does not stop it. One case.
- [ ] 3. A newer copy in the workspace stops it too, and the message says which of the two is newer by its commit, or that this is not known.
- [ ] 4. A ticket without a copy in the workspace and a check without a workspace go on as today. One case for each.
- [ ] 5. `dispatch.py advance` and `solo_run.py` give the same answer when they prepare a check.

## Constraints
- Files: `plugins/sdlc/scripts/dispatch.py`, `plugins/sdlc/scripts/solo_run.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1551: Read in full and tested in batch 5. An independent check stops when the ticket in the lane differs from the one on main. Commit d91677c5c784741de4264a42c984f797fd174260 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
