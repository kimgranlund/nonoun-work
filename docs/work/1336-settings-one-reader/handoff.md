---
id: T-1336
issue: 709
title: "sdlc: every script reads the project settings through one function"
type: chore           # feature | bug | chore | spike | idea
status: claimed        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1340]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-25
claimed_by: nonoun-author 2026-12-25
branch: lane/T-1336-t1336
worktree: ../nonoun-work.wt/T-1336-t1336
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Every script, hook and shell script of SDLC gets the project settings from one function, so that their place can change in one spot.

## Intent
- Do: move every read of `.sdlc/config` behind one function in `roots.py`, and one shell and hook route to it.
- Non-goals: a new place for the settings, new or changed settings, any change in what a command prints or does.
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/sdlc/state-folder.md`, accepted on 2026-12-25. Read "Decisions" and "What is in it today" first. `roots.read_config` exists; `tickets.py`, `plan_check.py` and `report.py` use it, the others build the path themselves. About 29 files under `plugins/sdlc/scripts/` name the file inside a function, among them `lane_shared.config`, `plugin_min.config_path`, `wtroot._config_root`, `gate_receipt.reuse_off`, `verify_scope.pilot_on`, `fanout.preflight` and some twenty functions of `tickets.py`; some hits are test helpers. Outside Python: `hooks/warn-risky-change.sh` and `scripts/records.sh`. `loosened.py` reads the file of a commit, not of the folder. `plugin_min.py` looks upward from a folder and then in the main checkout; that search stays as it is.

## Acceptance criteria
- [ ] 1. A list of all places that read the settings, made by a search and not from this ticket, is in the report, each with its new call.
- [ ] 2. A check in the selftests fails when a script or hook outside `roots.py` builds the path of the settings file. It is red for one planted reader in a script, one in a hook and one in a shell script. Test helpers that write a settings file are allowed.
- [ ] 3. With the one function pointed at another file in a test, every command that depends on a setting follows it: write areas, land gate, writer limit, gate files, minimum version, work root, ticket store and risky paths. Turning one reader back to its own path makes the test red.
- [ ] 4. A settings file that is missing, empty or unreadable gives the same result as before for each command of criterion 3, compared with the base commit.
- [ ] 5. `bash plugins/sdlc/scripts/check.sh --changed <base>` is green.

## Constraints
- No behaviour changes: a difference in output is a defect of this ticket.
- The change touches files listed under `gate_files:`, so the landing asks a person. It writes in the areas `tooling` and `contracts`, so it runs with no other SDLC ticket.
- Files: `plugins/sdlc/scripts/**`, `plugins/sdlc/hooks/**`
- Shared: `changelog.d/**`, `plugins/sdlc/AGENTS.md`, `docs/references/sdlc-internals.md`
