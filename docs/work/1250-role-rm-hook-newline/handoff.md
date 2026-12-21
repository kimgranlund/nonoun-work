---
id: T-1250
issue: 590
title: "sdlc: the role delete guard misses an rm that is not on the first line of a command"
type: bug             # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1250-t1250
worktree: ../nonoun-work.worktrees/T-1250-t1250
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A read-only role cannot remove files outside its throwaway folder, whichever line of the command holds the `rm`.

## Context
`plugins/sdlc/hooks/block-role-rm.sh` splits the command with `shlex` (`punctuation_chars=';&|()'`, `whitespace_split`). A line break counts as whitespace there, not as a command separator, so the second line becomes arguments of the first command: `echo hi` then `ls x` on the next line gives the words `echo hi ls x`, while `echo hi; ls x` gives two commands. An `rm` on a later line is therefore never examined. Confirmed on the tokenizer with a harmless command; the hook itself was not run end to end. T-1242 left the same follow-up. The hook also allows a command it cannot split (an unclosed quote), which an apostrophe in heredoc text can cause.

## Acceptance criteria
- [ ] A command whose first line is harmless and whose later line removes a path outside the prefix is denied (exit 2); the case fails on the present hook.
- [ ] The same holds after a heredoc, with and without an apostrophe in the heredoc text. The word `rm` inside heredoc text alone does not deny the command.
- [ ] A line break inside quotes and a backslash line continuation do not split a command.
- [ ] A multi-line command that removes only paths under the prefix is still allowed, and a 20 KB heredoc still leaves the hook in under 2 seconds.
- [ ] Any other hook that splits commands the same way has the same case, or the outcome says none does.
- [ ] `bash plugins/sdlc/scripts/hook-selftest.sh`, `python3 plugins/sdlc/scripts/check.py` and `git diff --check` pass, and CHANGELOG Unreleased names the change.

## Constraints
Local checks only. Tests feed command text to the hook as JSON; no test runs a real removal.
