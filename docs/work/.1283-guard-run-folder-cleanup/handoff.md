---
id: T-1283
issue: 652
title: "sdlc: guard the run-folder cleanup that still removes by force"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-22
claimed_by: nonoun-author 2026-12-22
branch: lane/T-1283-t1283
worktree: ../nonoun-work.wt/T-1283-t1283
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
The run-folder cleanup removes only what its own dead or finished run left behind, says what it keeps, and a lane that is kept leaves no copied records in the main checkout.

## Context
Follow-up to #647 (T-1278), found by its builder and its verifier. T-1278 guarded `wtroot.py` sweep and its `lanes.py` caller with `scratch_block` (a folder with a foreign, locked, used or edited checkout, or a commit no ref holds, stays). Two other cleanups were outside its plan, all in `plugins/sdlc/scripts/`:

- `reap-tmp-worktrees.sh` removes the prefix of a dead `run.sh` run with `git worktree remove --force --force` and `rm -rf`, with no look inside.
- `dispatch.py` `remove_tmp` does the same for a run that has just been recorded. Here the role was told that the folder is throwaway, so its edited and detached worktrees go by design. A locked tree, one in use, and a checkout another repository registered are not the run's to drop.
- `dispatch.py` `sweep_tmp` says nothing about a folder the sweep keeps (it drops the `kept: <why>` verdicts).
- `lanes.py` carries a lane's records into the main checkout before its last identity check. A stop there drops the archive ref but leaves the copied records (T-1262: a kept lane leaves nothing there).

## Repro
1. In a disposable repository make `<root>/tmp/builder-<dead pid>/w` with `git worktree add --detach --lock`, edit a file, and run `reap-tmp-worktrees.sh <top>`. The edit is gone.
2. Do the same under a dispatch's tmp prefix, locked, and call `remove_tmp`. The locked tree is gone.
3. Leave an edited expired run folder and run `dispatch.py record`. Nothing names the folder it kept.
4. Detach a lane's HEAD while `close` carries the records. The lane is kept, and its records are in the main checkout.

## Expected
Unsafe folders stay and are named with their reason. A finished run's own edited or detached throwaway worktree still goes. A clean dead prefix still goes, with its registration.

## Acceptance criteria
- [ ] 1. The reaper keeps a dead run's prefix that `scratch_block` protects (foreign, locked, used, edited, or at a commit no ref holds), with its registration and bytes, and still removes a clean one. It still exits 0 and changes no caller's exit code. Removing the guard fails the case.
- [ ] 2. `remove_tmp` keeps a prefix that holds a locked tree, a tree in use, or a checkout another repository registered, and prints which and why. It still removes the run's own edited and detached worktrees. Removing the guard fails the case.
- [ ] 3. `dispatch.py record` prints one line per folder the sweep keeps for a `scratch_block` reason, and counts instead of listing past the limit that unmarked folders have. A live or recent folder stays unmentioned.
- [ ] 4. A lane stopped at the last check of `close` leaves the main checkout's records as they were: no new file, and an existing one keeps its bytes. Restoring the old order or leaving the copies fails the case.
- [ ] 5. The `wtroot.py` module text that says `lanes.py sweep` filters by `mine()` is corrected, and `python3 plugins/sdlc/scripts/check.py`, `python3 scripts/check-packaging.py`, the selftest of each changed script and `git diff --check` pass.

## Constraints
- Disposable repositories, isolated HOME and TMPDIR, stubbed gh. Never run a cleanup against the real repository or its `.wt` folder.
- Reuse `scratch_block`; do not write a second set of rules. No global `git worktree prune`.
- Files: `plugins/sdlc/scripts/**`, `plugins/sdlc/references/worktrees.md`, `plugins/sdlc/AGENTS.md`, `docs/references/sdlc-internals.md`, `changelog.d/**`

## Outcome

2026-12-22 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 68f605c198bf
- Changed: see commits
- Commits: 32c3792 T-1283: guard the run-folder cleanup and the record copy
- Check: 1 reaper keeps a protected dead prefix, removes a clean one, exit 0: pass
- Check: 2 `remove_tmp` keeps locked, used and foreign prefixes, still removes its own edited and detached t...: pass
- Check: 3 `record` names each folder the sweep keeps, counts past the limit, silent on live and recent: pass
- Check: 4 a lane stopped at the last check leaves the main checkout's records as they were: pass
- Check: 5 module text corrected, checks and selftests pass: pass
- Follow-up: fix-now: plugins/sdlc/scripts/wtroot.py:82 the Importable: list lost... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/run.sh:591 the exit cleanup of a run's own... -> notes.md
- Follow-up: fix-now: plugins/sdlc/scripts/fanout.py:285 the help text still says the... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/run-selftest.sh:543 the fixture changed: a... -> notes.md
- Follow-up: note: the lanes.py shards took 26 min and 11 min on a loaded host, so... -> notes.md
- Follow-up: note: the worktree hook refused the brief's nonoun-work.wt/tmp throwaway... -> notes.md
