---
id: T-1139
issue: 339
title: "design browser runner: pasteable next: command and a strict test window"
type: bug             # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1136]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1139-t1139
worktree: ../nonoun-work.worktrees/T-1139-t1139
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
The design browser runner prints a stale-inputs recovery command that can be pasted as printed, and the runner's test helper `host()` ends a call at a hard deadline that names whether it found a stub mid-run.

## Context
- Found by the T-1136 verifiers (#336), both marked fix-now. Records: `.sdlc/runtime/tasks/1136-design-browser-foreground-checks/verifier-L3.md` and `verifier-L3-2.md` (local).
- `scripts/check-design-browser.sh` (around line 402): the stale-inputs `next:` line prints its placeholder shell-quoted (`--results \<new\ dir\>`), so a reader cannot paste it. Editing the runner changes its input fingerprint, so the real-run records must be taken again after the fix.
- `scripts/test-design-browser.sh` (around lines 69 to 85): after its timer, `host` waits up to 200 polls for a planned stub to be mid-run, so it is no longer a hard deadline. A gate that exits in that time returns its own status instead of 124, and the fallback sends TERM and returns 124 with no message. `mid_stub` reads the last `exec.log` line without knowing it belongs to the current call.
- Run browser work through `gate_lock` with a scratch Playwright project outside the repo; a full suite run takes about 900 s, so use the partitioned path (`--only pending --window`, then `--summary`).
- outcome metric: `bash scripts/test-design-browser.sh` exit 0 on 3 consecutive runs, and the printed `next:` line runs as pasted; before: the `next:` line fails to paste.

## Acceptance criteria
- `scripts/test-design-browser.sh` gains a case that pastes the printed stale-inputs `next:` command and runs it; it fails on the base runner and passes after.
- `host()` stops a call no later than its stated window plus a fixed bound, prints which path ended it (stub mid-run or fallback), and ignores log lines from earlier calls; a case covers a gate that exits during the wait.
- `bash scripts/test-design-browser.sh` exits 0 on 3 consecutive runs, and a phase sweep of the short-window case (20 launches in 50 ms steps) is all green.
- A fresh partitioned real run ends with `--summary` reporting every registered check passed for the current revision and inputs.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.

## Outcome

2026-12-19 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: b49514d1bdbe
- Changed: see commits
- Commits: d0b63b0 T-1139: pasteable stale-inputs next: line and a bounded test window; ba60470 T-1139: record lane T-1139-t1139
- Check: 1 pasted stale-inputs next: case, red on base and green after: pass
- Check: 2 host() bound, named path, earlier-call lines ignored, exit-during-wait case: pass
- Check: 3 3 consecutive exit 0 and the 20-launch phase sweep: pass
- Check: 4 fresh partitioned real run, --summary all passed for current revision and inputs: pass
- Check: 5 check-packaging.py and git diff --check: pass
- Follow-up: note: scripts/test-design-browser.sh host has no case that forces the... -> notes.md
- Follow-up: note: the redck.py deviations run printed no process deviation lines. -> notes.md
