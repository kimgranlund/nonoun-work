---
id: T-1242
issue: 577
title: "sdlc: the stdin hook stalls every long role command for up to ten minutes on macOS"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1242-t1242
worktree: ../nonoun-work.worktrees/T-1242-t1242
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A role's long Bash command starts at once.

## Context
Found 2026-12-20 while building T-1230 and T-1238. `plugins/sdlc/hooks/close-role-stdin.sh` line 23 tests for a blank command with `${cmd//[[:space:]]/}`, which bash 3.2 (the macOS default) runs in far worse than linear time: 1 s at 1.1 KB, 8 s at 2.7 KB, 48 s at 5.5 KB. A 20 KB heredoc runs into the 600 s hook limit. In one maintainer's run records 124 role commands over 6,000 characters took 5.5 hours together, and it is the likely cause of the 43 minute T-1201 stall. `[[ $cmd =~ [^[:space:]] ]]` gives the same answer in no measurable time. `hook-selftest.sh` already has a 2 second test at 20 KB for this trap, but it lists its hooks by hand and this one is missing.

## Acceptance criteria
- [ ] A 20 KB heredoc command in a role run leaves `close-role-stdin.sh` in under 2 seconds with the command wrapped and unchanged inside. The base does not finish in 2 seconds.
- [ ] A command of only spaces, tabs and newlines still leaves the hook with no output; a command with text after 20 KB of blanks is still wrapped.
- [ ] The speed test in `hook-selftest.sh` covers every hook that `hooks.json` runs on Bash, and fails naming a hook that is registered but not listed.
- [ ] No other hook uses a character-class `${var//[class]/}` on the command text.
- [ ] `bash plugins/sdlc/scripts/hook-selftest.sh`, `python3 plugins/sdlc/scripts/check.py` and `git diff --check` pass, and CHANGELOG Unreleased names the change.

## Constraints
Local checks only.

## Outcome

2026-12-20 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: a28e59bbba29
- Changed: see commits
- Commits: 6f8da3a T-1242: the stdin hook tests for a blank command in no time (#577); 0be682d T-1242: record lane T-1242-t1242
- Check: 1 20 KB heredoc leaves `close-role-stdin.sh` in under 2 seconds, wrapped and unchanged; the base do...: pass
- Check: 2 Blank-only command gives no output; text after 20 KB of blanks is wrapped: pass
- Check: 3 The speed test covers every Bash hook in `hooks.json` and fails naming an unlisted one: pass
- Check: 4 No other hook uses a character-class pattern replace: pass
- Check: 5 Checks pass and CHANGELOG Unreleased names the change: pass
- Follow-up: decide: plugins/sdlc/hooks/block-role-rm.sh: an rm -rf /etc/x on the line... -> notes.md
