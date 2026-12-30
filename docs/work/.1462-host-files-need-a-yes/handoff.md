---
id: T-1462
issue: 919
title: "sdlc: a file of the host needs more than a mention to be landed"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
A landing changes a settings file of the host only when the ticket says that it shall change it.

## Intent
- Do: read the permission from the part of the ticket that lists its files, and choose the hook tests when `dispatch.py` changes.
- Non-goals: a new list of protected files; a change to who may approve.
- Done when: the criteria below hold.

## Context
`named_in` in `plugins/sdlc/scripts/lane_landing.py` looks for the path in the whole ticket. `named_in("Context example .mcp.json", ".mcp.json")` is true, so a ticket that only quotes the file as an example allows a change to it. `plugins/sdlc/scripts/check_select.py` does not choose `hook-selftest` for a change to `dispatch.py`, although the hook calls `dispatch.py ui-mode`. Rows 188 and 2110 of `docs/reports/2026-12-30-open-notes-sdlc.md`.

## Acceptance criteria
- [ ] 1. A path that stands only under Goal, Context, a repro or an example does not permit the change. The landing stops and says where to name the file. The case is red with the code of today.
- [ ] 2. A path in the `Files:` or `Shared:` line of the Constraints permits it, and so does a glob there that matches it.
- [ ] 3. The report names each ticket of the last 200 closed ones that changed such a file and would now stop, and the line that would have permitted it.
- [ ] 4. A change to `dispatch.py` alone chooses `hook-selftest`.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/lane_landing.py`, `plugins/sdlc/scripts/lanes_tests/landing.py`, `plugins/sdlc/scripts/check_select.py`, `plugins/sdlc/references/worktrees.md`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L2 · verdict: closed by reason (Built by codex in PR #931, checked by nonoun-author at 885e4379b, merged with c70ee9019. Read in full, the risky parts tried.) · verifier: none · base: none
- Changed: see commits
- Commits: none
