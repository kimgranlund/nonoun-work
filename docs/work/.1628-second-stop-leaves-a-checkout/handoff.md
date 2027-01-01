---
id: T-1628
issue: 1260
title: "sdlc: a second stop signal leaves no checkout behind"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A person who stops a role twice, because the first time seems to do nothing, finds no folder left over.

## Intent
- Do: Let the cleanup of `run.sh` finish when a second signal arrives while it runs.
- Non-goals: A longer limit for the owner; removing a checkout that holds work; Claude Code roles, which do not run through `run.sh`.
- Done when: the criteria below hold.

## Context
Found with T-1605 (#1208, #1258). Two TERM signals 800 ms apart to the lifecycle owner end the run after 0.86 s. Git then still lists a clean detached checkout under the prefix of the runner, and it stays on disk. It was so before T-1605 too. #1258 shows the two commands. A later sweep finds such folders, so nothing is lost, but they stay until then.

## Acceptance criteria
- [ ] 1. A case sends TERM twice, 800 ms apart, to the owner. It fails on main and passes after the repair: exit 143, no checkout listed, no folder left. The same for INT twice and for TERM after INT.
- [ ] 2. With three or more signals the cleanup still runs only once, and the owner still ends within its five seconds.
- [ ] 3. A checkout with changes or with commits of its own stays, with the reason printed, as today.
- [ ] 4. A role that ignores TERM is still ended.

## Constraints
- Files: `plugins/sdlc/scripts/run.sh`, `plugins/sdlc/scripts/run_lifecycle.py`, `plugins/sdlc/scripts/run-selftest.sh`, `plugins/sdlc/scripts/lifecycle-selftest.py`
- Shared: `changelog.d/**`, `docs/references/sdlc-internals.md`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1628: Read in full and checked together with six other pull requests in the long check on the Mac. Commit 328a62e8123f1d2debc06df6e00e4def361b81a2 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
