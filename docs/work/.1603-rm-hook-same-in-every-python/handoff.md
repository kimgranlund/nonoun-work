---
id: T-1603
issue: 1206
title: "sdlc: the hook against deletions reads a command alike in every Python version"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
The hook that stops a role from deleting files gives one answer on every machine.

## Intent
- Do: Show the difference that you found in the parser of `block-role-rm.sh`, and close it on the safe side.
- Non-goals: New kinds of commands to stop; a command that is allowed today and becomes refused for another reason; other hooks, except for the list below.
- Done when: the criteria below hold.

## Context
While working on T-1596 (#1197) codex reported that `plugins/sdlc/hooks/block-role-rm.sh` holds a parser that depends on the Python version. It lies outside the files of that ticket. The hook reads a shell command with `shlex` and catches `ValueError` and `RecursionError`.

## Acceptance criteria
- [ ] 1. The pull request shows the command that gets two answers, the Python versions, and both answers. If the only difference is the wording of a message, it says so and changes nothing else.
- [ ] 2. A command that the hook cannot read is refused in every version, as today. No command that is refused today in some version becomes allowed.
- [ ] 3. The limit is set by the hook and not by the interpreter. A case is red without it, also on Python 3.9.
- [ ] 4. The selftest of the hooks passes with Python 3.9 or 3.10 and with 3.13. The other hooks were searched for the same pattern, and the report names what was looked at.

## Constraints
- Files: `plugins/sdlc/hooks/block-role-rm.sh`, `plugins/sdlc/scripts/hook-selftest.sh`
- Shared: `changelog.d/**`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1603: Read in full. The hook tests of the second half passed in the long check. Commit 971f7793164aec65dde80ae07b3740975c6e2174 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
