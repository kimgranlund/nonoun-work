---
id: T-1317
issue: 690
title: "sdlc: opening a lane does not walk an ignored node_modules at the top"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: [T-1306]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-24
claimed_by: nonoun-author 2026-12-25
branch: lane/T-1317-t1317
worktree: ../nonoun-work.wt/T-1317-t1317
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Opening and landing a lane does not list every file of an installed package folder.

## Context
`ignored_files` (`lanes.py`) skips the `DISPOSABLE` folders inside an ignored folder, but not when the ignored folder is one itself: git reports `node_modules/` as one entry and the walk starts inside it. `tool_stamps` then stores each file in `sdlc-tool-files.json`, at open and at each gate (read from the code, not measured).

## Acceptance criteria
- [ ] 1. An ignored folder whose own name is in `DISPOSABLE` yields nothing, at the top or deeper. An untracked one that is not ignored is listed as before.
- [ ] 2. `close`, `sweep` and `finish` drop and keep the same files as before: their cases pass unchanged.
- [ ] 3. A selftest case has a top-level ignored `node_modules/` with a file and fails without the rule.
- [ ] 4. The report gives the time of `ignored_files` before and after on a folder of 20,000 files.

## Constraints
- Starts after release 1.0.88 (maintainer decision 2026-12-24).
- No GitHub writes, no CI, no paid calls, no installs.
- Files: `plugins/sdlc/scripts/lane_closing.py`, `plugins/sdlc/scripts/lanes_tests/closing.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-25 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L2 (opus) · base: ccf915c640d8
- Changed: see commits
- Commits: 262b496 T-1317: sdlc: opening a lane does not walk an ignored node_modules at the top; 6b6bb41 T-1317: record lane T-1317-t1317
- Check: 1 An ignored folder whose own name is in `DISPOSABLE` yields nothing, at the top or deeper; an untr...: pass
- Check: 2 `close`, `sweep` and `finish` drop and keep the same files as before, their cases pass unchanged: pass
- Check: 3 A selftest case has a top-level ignored `node_modules/` with a file and fails without the rule: pass
- Check: 4 The report gives the time of `ignored_files` before and after on a folder of 20,000 files: pass
- Follow-up: note: plugins/sdlc/scripts/lane_closing.py:398: an ignore pattern such as... -> notes.md
- Follow-up: note: the builder's check.sh --changed run 18 jobs ok was not repeated... -> notes.md
- Follow-up: note: the run of shards 8, 24 and 29 passed the 595s Bash limit under... -> notes.md
