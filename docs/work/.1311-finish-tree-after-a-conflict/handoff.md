---
id: T-1311
issue: 684
title: "sdlc: a finish stopped by a conflict gives safe advice and checks what is added there"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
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

## Outcome

2026-12-25 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 3a647816ac25
- Changed: see commits
- Commits: c9df47c T-1311: sdlc: finish says what to do with a merge that was made by hand; b1eb0f4 T-1311: record lane T-1311-t1311
- Check: 1 Resolved merge in progress: the refusal says to commit there, names the command, says nothing abo...: pass
- Check: 2 Unresolved conflicts name the files; other uncommitted changes keep the present message: pass
- Check: 3 Hand-commit files are held to claims and printed; a file outside stops before `into` moves; a res...: pass
- Check: 4 The first landing without a conflict prints and does the same as before: pass
- Check: 5 Each rule has a selftest case that fails without it: pass
- Follow-up: decide: plugins/sdlc/scripts/lane_landing.py:681 a commit that resolves a... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/lane_landing.py:669 a conflict marker or a... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/lane_landing.py:599 with gate_files: set a... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/lane_landing.py:177 noted records every commit... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/lane_landing.py:174 a failing rev-list reads... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/lane_landing.py:687 "amend that commit" does... -> notes.md
- Follow-up: note: check.sh --changed has no receipt for this tree and was not rerun... -> notes.md
