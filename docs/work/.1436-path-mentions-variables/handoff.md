---
id: T-1436
issue: 870
title: "dev-tools: path_mentions reads names put together at run time, also on Linux and in a partial clone"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
---

## Goal
`path_mentions.py` finds a path that a program puts together at run time, and we know that it works outside macOS.

## Intent
- Do: more forms of a variable inside a path, and runs on Linux and in a partial clone.
- Non-goals: running or parsing the programs it reads; Windows.
- Done when: the criteria below hold.

## Context
The script lists what names a path before a move. `VARIABLE` in `plugins/dev-tools/skills/repo-organization/scripts/path_mentions.py` knows `${x}`, `$x` and `{x}`, but not `{self.name}`, `{x[0]}` or `%s`. The check of T-1383 found this. The script was tried on macOS only, and never in a partial or shallow clone.

## Acceptance criteria
- [ ] 1. A line with `{self.name}`, `{x[0]}`, `{x!r}`, `{x:03d}`, `%s`, `%d` or `%(name)s` inside a path to move is listed with `?` and its reason. One case for each, red without the change.
- [ ] 2. A percent sign that is no variable, such as `50%`, `%20` in an address or a date format, gives no new line. One case for each.
- [ ] 3. The tests pass on Linux. The report names the system, the Python and the Git version.
- [ ] 4. In a shallow clone and in a clone with `--filter=blob:none` the script gives the same list as in a full clone, or says what it cannot see. It fetches nothing. A test makes both clones locally.
- [ ] 5. On this repository, for `plugins/design/shared`, the report compares the list before and after and explains every added line.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/dev-tools/skills/repo-organization/**`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Built by codex in PR #875, checked by nonoun-author at cbb1dd05d, merged with 5e95ab854. 55 tests pass here. On this repository it finds one more place than before, and that place is right.) · verifier: none · base: none
- Changed: see commits
- Commits: none
