---
id: T-1337
issue: 710
title: "sdlc: project settings live in a block of AGENTS.md"
type: feature        # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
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

## Outcome

2026-12-26 · lane: solo L3 · verdict: closed by reason (delivered by the solo agent (level L3); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 67c8b82c38cf
- Changed: see commits
- Commits: 5544246 T-1337: every page names the settings block, and the missing proofs; 729d96b T-1337: every page that explains a setting belongs to its files; fa15674 T-1337: the generated Codex roles belong to its files; 99e07a3 T-1337: project settings live in a block of AGENTS.md; 9b456a1 T-1337: record lane T-1337-t1337
- Check: 1 A project with the block and no `.sdlc/config` behaves the same as one with the same lines in the...: pass
- Check: 2 Each fault makes the five commands refuse with the line and the reason, and a `plugin_min:` file ...: pass
- Check: 3 `loosened.py` gives the same signs for the block as for the file: pass
- Check: 4 Setup leaves the block byte for byte, remove keeps it and says so, check warns above 1,500 bytes: pass
- Check: 5 `setup --init` in a new project writes into the block and makes no `.sdlc/config`: pass
- Check: 6 The references that explain a setting name the block and say the old file is still read: pass
- Deviation: loosened check approved: Kim, AskUserQuestion 2026-12-25: 'Approve it (Recommended)' for the gate files stop of T-1337 (hook-selftest.sh, onboard.py, roots.py, settings_check.py): 13 of 76 jobs fail with main's versions, 11 pass with the new roots.py, the last two because the old settings_check.py names code and wording this ticket changed: gate files: plugins/sdlc/scripts/hook-selftest.sh, plugins/sdlc/scripts/onboard.py, plugins/sdlc/scripts/roots.py, plugins/sdlc/scripts/settings_check.py: main's own checks refused the change
- Follow-up: fix-now: plugins/sdlc/scripts/changelog.py:99 the refusal tells the user to... -> notes.md
- Follow-up: decide: plugins/dev-tools/skills/git-bare-repo-setup/SKILL.md:36 says... -> notes.md
- Follow-up: note: rule proofs attempt 1 found missing are now proven -> notes.md
- Follow-up: note: attempt 1's loosened line is cleared: loosened.py selftest shows... -> notes.md
- Follow-up: note: bash plugins/sdlc/scripts/hook-selftest.sh PASS -> notes.md
- Follow-up: note: reviewed tree equals the review sha git diff --stat 5544246cbbc9... -> notes.md
- Follow-up: note: builder report says changelog.py and wtroot.py root end in a... -> notes.md
- Follow-up: note: the builder report points to a rule-proofs/ folder that is not in... -> notes.md
- Follow-up: note: the lane copy of docs/work/1337-settings-in-agents-md/handoff.md... -> notes.md
