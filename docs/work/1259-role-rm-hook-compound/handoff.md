---
id: T-1259
issue: 611
title: "sdlc: the role delete guard does not examine rm after then, do or a brace, nor inside a quoted substitution"
type: bug             # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1259-t1259
worktree: ../nonoun-work.worktrees/T-1259-t1259
budget_usd: 20
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal

The guard that keeps a read-only role from deleting outside its throwaway folder also reads an `rm` that is not the first word of a simple command.

## Context

Found by the builder and the verifier of T-1250 (#590), which made the guard read every line. These gaps are older than that change. The code is `plugins/sdlc/hooks/block-role-rm.sh`; its cases are in `plugins/sdlc/scripts/hook-selftest.sh`. T-1250 may have put shared code in another hook file: read who uses it before you change it. The rule itself does not change: under the prefix is allowed, outside is denied.

## Repro

Feed each command to the hook as a read-only role, as the selftest does. All exit 0 today, and each should be denied:

1. `if true; then rm /etc/x; fi`
2. `for f in a; do rm /etc/x; done`
3. `{ rm /etc/x; }`
4. `echo "$(rm /etc/x)"`
5. `echo $'it\'s'` and then `rm /etc/x` on the next line

## Expected

The guard examines the command after a shell keyword or an opening brace, and the commands inside a double-quoted `$(...)` or backticks.

## Actual

Exit 0 for each.

## Acceptance criteria

1. The five commands above are denied, and each case fails on the present hook. `else`, `elif`, `while`, `until`, `!` and `time` before `rm` count as well.
2. The same shapes with every operand under the prefix are not denied.
3. No new false refusals: `rm /etc/x` as text stays allowed in a single-quoted string, in a double-quoted string without a substitution, in a comment, in the body of a quoted heredoc, and as an argument such as `grep then rm-notes.md`. The present cases still pass.
4. A command the guard cannot read, such as one with an unclosed quote, is allowed today. When such a command holds the word `rm`, `unlink` or `rmdir` in a place that could run, the guard denies it and says why; without such a word it stays allowed. Say in the report which commands this newly refuses.
5. A 20 KB command is judged in under 2 seconds.
6. `bash plugins/sdlc/scripts/hook-selftest.sh`, `python3 plugins/sdlc/scripts/check.py` and `git diff --check` pass, the header comment of the hook says what it now reads, and CHANGELOG Unreleased names the change.

## Constraints

- Use neither a new dependency nor a real delete in a test: the hook only judges the text.
- The failing cases land with the fix.
