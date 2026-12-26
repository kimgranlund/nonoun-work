---
id: T-1337
issue: 710
title: "sdlc: project settings live in a block of AGENTS.md"
type: feature        # feature | bug | chore | spike | idea
status: claimed        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1336]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-25
claimed_by: nonoun-author 2026-12-25
branch: lane/T-1337-t1337
worktree: ../nonoun-work.wt/T-1337-t1337
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A project keeps its SDLC settings in one block of the root `AGENTS.md`, and a broken block stops work instead of switching a protection off.

## Intent
- Do: read the block, keep reading the old file, watch the block for loosened settings, and set new projects up with it.
- Non-goals: moving existing projects (T-1339), new settings, a second format.
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/sdlc/state-folder.md`, accepted on 2026-12-25. Read "Decisions" and "Settings in AGENTS.md" first. After T-1336 one function in `roots.py` reads the settings. `loosened.py` watches four keys under the fixed path `.sdlc/config` (`CONFIG`). `onboard.py` already manages two marked blocks in `AGENTS.md`, the managed block and the routes block, and both carry a hash; this block belongs to the project and carries none.

## Acceptance criteria
- [ ] 1. A project with the block and no `.sdlc/config` behaves the same as one with the same lines in the file, for every setting in the reader test of T-1336.
- [ ] 2. One marker missing, two blocks, an unknown key, a value that cannot be read, and settings in both places: each makes `lanes.py open`, `lanes.py finish`, `dispatch.py prepare`, `solo_run.py run` and `run.sh` refuse with the line and the reason. One case per fault. A `.sdlc/config` that holds only `plugin_min:` beside the block is allowed, and its version counts.
- [ ] 3. `loosened.py` gives the same signs for the block as for the file, also when a change removes the whole block, and gives none when the same settings move from the file to the block.
- [ ] 4. `onboard setup` leaves the content of the block unchanged byte for byte, `onboard remove` leaves the block and says so, and `onboard check` warns above 1,500 bytes.
- [ ] 5. `onboard setup --init` in a new project writes its first setting into the block and makes no `.sdlc/config`.
- [ ] 6. The references that explain a setting name the block, and say that the old file is still read.

## Constraints
- Only the root `AGENTS.md` counts, never one in a subfolder.
- A `.sdlc/config` with an unknown key keeps working as today: the strict reading is for the block only.
- Files: `plugins/sdlc/scripts/**`, `plugins/sdlc/skills/**`, `plugins/sdlc/hooks/warn-risky-change.sh`, `docs/references/glossary.md`, `docs/references/claude-hooks.md`, `plugins/sdlc/references/**`, `plugins/sdlc/agents/**`, `plugins/sdlc/adapters/codex/agents/**`
- Shared: `changelog.d/**`, `plugins/sdlc/AGENTS.md`, `docs/references/sdlc-internals.md`
