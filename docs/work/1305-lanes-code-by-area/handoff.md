---
id: T-1305
issue: 678
title: "sdlc: the working code of lanes.py lives in one module per area"
type: chore           # feature | bug | chore | spike | idea
status: ready     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1304]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-23
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Two tickets that change different areas of `lanes.py` do not meet in its working code or its usage text.

## Context
The plan and its numbers: `docs/planning/sdlc/landing-refactor.md`.

`dispatch.py`, `fanout.py`, `solo_run.py`, `tickets.py` and others import names from `lanes`. A landing runs `lanes.py` from the main checkout while it replaces that checkout's files, so a module loaded late could come from the new version.

## Acceptance criteria
- [ ] 1. The working code is in modules by the same areas as the tests (T-1304), each with the part of the usage text that describes it, plus one for shared helpers. Modules depend on each other in one direction, and a check fails on a cycle.
- [ ] 2. `lanes.py` is the command: it reads the arguments and passes on every name that another script or test takes from it today. No importing script changes.
- [ ] 3. Every moved function and class has the same syntax tree as on the base; none is missing or there twice. Changes that a move needs are listed in the report, and nothing else changes.
- [ ] 4. `lanes.py --help` and the help of each command are the same byte for byte.
- [ ] 5. A name a test or another script replaces at run time still takes effect. The report lists each such place.
- [ ] 6. Planted faults aim at the module that holds the marked line, and their number is the same, each seen red.
- [ ] 7. A case replaces the script files in the main checkout during a `finish`, and the landing ends with the version it started with.
- [ ] 8. The full selftests of `lanes.py` and of the scripts that import it pass.

## Constraints
- Starts after T-1304 has landed.
- Move only. A fault you find goes under Notes.
- No GitHub writes, no CI, no paid calls, no installs.
- Files: `plugins/sdlc/scripts/lanes.py`, `plugins/sdlc/scripts/lane_*.py`, `plugins/sdlc/scripts/lanes_tests/**`, `plugins/sdlc/scripts/check.sh`, `plugins/sdlc/scripts/check_select.py`, `.sdlc/config`
- Shared: `changelog.d/**`, `docs/references/sdlc-internals.md`, `plugins/sdlc/AGENTS.md`
