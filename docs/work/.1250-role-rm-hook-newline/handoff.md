---
id: T-1250
issue: 590
title: "sdlc: the role delete guard misses an rm that is not on the first line of a command"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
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

## Outcome

2026-12-21 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: c840161dfd5d
- Changed: see commits
- Commits: 2eef5c0 T-1250: record lane T-1250-t1250
- Check: 1 later-line removal outside the prefix is denied, and fails on the present hook: pass
- Check: 2 same after a heredoc, with and without an apostrophe; heredoc text alone does not deny: pass
- Check: 3 quoted line breaks and backslash continuation do not split: pass
- Check: 4 multi-line removal under the prefix allowed, 20 KB heredoc under 2 seconds: pass
- Check: 5 other hooks: pass
- Check: 6 the three commands pass and CHANGELOG names the change: pass
- Follow-up: decide: plugins/sdlc/hooks/block-role-rm.sh:72 an escaped quote in $'...'... -> notes.md
- Follow-up: decide: plugins/sdlc/hooks/block-role-rm.sh:217 an rm after then, do or {... -> notes.md
- Follow-up: note: plugins/sdlc/hooks/warn-risky-change.sh:57 a heredoc apostrophe... -> notes.md
