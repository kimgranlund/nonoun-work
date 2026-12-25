---
id: T-1311
issue: 684
title: "sdlc: a finish stopped by a conflict gives safe advice and checks what is added there"
type: bug             # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1306]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-24
claimed_by: nonoun-author 2026-12-25
branch: lane/T-1311-t1311
worktree: ../nonoun-work.wt/T-1311-t1311
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Work done by hand in the finish tree is not thrown away on `finish`'s advice, and does not land unchecked.

## Context
With `write_areas: on`, `fresh_land` (`lanes.py`) refuses a finish tree with uncommitted changes that lacks the lane's present tip: "move them to the lane or discard them". When the changes are a resolved conflict of a merge in progress, they only need a commit there. `claims_stop` checks claims and the verdict against the lane, so a commit made by hand in the finish tree lands with only the gate to check it (seen with a conflict resolved by hand, T-1288).

## Acceptance criteria
- [ ] 1. When the finish tree holds a merge in progress whose conflicts are resolved, the refusal says to commit there and names the command. It says nothing about discarding.
- [ ] 2. With unresolved conflicts it names the files. Other uncommitted changes keep the present message.
- [ ] 3. Files that a hand commit in the finish tree changes, beyond what the merge of the lane and main gives, are held to the lane's claims and are printed. A file outside them stops the landing before `into` moves. A resolved conflict may touch only the files that were in conflict.
- [ ] 4. The first landing without a conflict prints and does the same as before.
- [ ] 5. Each rule has a selftest case that fails without it.

## Constraints
- Starts after release 1.0.88 (maintainer decision 2026-12-24).
- No GitHub writes, no CI, no paid calls, no installs.
- Files: `plugins/sdlc/scripts/lane_*.py`, `plugins/sdlc/scripts/lanes_tests/**`
- Shared: `changelog.d/**`, `plugins/sdlc/references/worktrees.md`
