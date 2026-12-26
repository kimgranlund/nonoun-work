---
id: T-1339
issue: 712
title: "sdlc: onboard moves a project out of the .sdlc folder"
type: feature        # feature | bug | chore | spike | idea
status: claimed        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1338]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-25
claimed_by: nonoun-author 2026-12-26
branch: lane/T-1339-t1339
worktree: ../nonoun-work.wt/T-1339-t1339
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
One command moves an existing project out of the tracked `.sdlc/` folder without losing a record, and this repository is moved with it.

## Intent
- Do: `onboard.py move-state` with a preview, `--apply` and `--finish`, and the move of this repository.
- Non-goals: dropping the old layout, moving other repositories.
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/sdlc/state-folder.md`, accepted on 2026-12-25. Read "Decisions" and "Moving a project" first. An older version finds no settings after the move and works on without protections; tried with 1.19.1. With a `.sdlc/config` that holds only `plugin_min:` its version check refuses. `tickets.py` of 1.19.1 does not ask that check. In this repository the hand-written lines at the top of `.sdlc/CONTEXT.md` ("Other records") must be kept, `area: tooling` and `.gitignore` name files in the folder, and `gate_files:` takes 3,262 of the 4,485 bytes of the settings.

Left by T-1338: `check_select.py` writes `.sdlc/runtime/` without the ignore file; a project set up with the code of T-1337 (settings in `AGENTS.md`) still tracks `.sdlc/CONTEXT.md` and its neighbours, so the move must take that state as a start too; a project with a tracked `.sdlc/_templates/` must not have it ignored without a word.

## Acceptance criteria
- [ ] 1. Without `--apply` the command prints every move and changes nothing. With it, a second run changes nothing.
- [ ] 2. It refuses while a lane, a run or an unread message is open, and names it.
- [ ] 3. Afterwards every tracked part is in its new place with the same content, hand-written lines included; ignored files are untouched; a file it does not know stays and is named.
- [ ] 4. After the move `.sdlc/config` holds only the `plugin_min:` line. With the scripts of the last version before the new place, starting a role and opening a lane both refuse. `--finish` removes the file, and `git ls-files .sdlc` prints nothing.
- [ ] 5. A run that is stopped after any step can be started again and ends in the same state.
- [ ] 6. This repository is moved: its block is at most 1,500 bytes, every file that a `gate_files:` line covered before is still covered (shown by a list from both versions), and `check.sh --changed <base>` is green.
- [ ] 7. The docs that describe this repository's own `.sdlc/` files name their new places; the search and its result are in the report.
- [ ] 8. The changelog says how to move and when to run `--finish`.

## Constraints
- The landing changes watched settings and asks a person. Show that no protection is lost.
- Try the command on copies of a project; ignored files in this repository's `.sdlc/` (records, `runtime/factory/`, mail) stay untouched.
- The lane has no ignored files of the main checkout. After the landing the factory checks that they are still there.
- `plugin_min:` gets 1.22.0. sdlc 1.21.0 is released and does not know the new place; 1.22.0 is the next release and ships it. Do not raise the version in the plugin manifests here, the release does that. Until then `dispatch.py prepare`, `solo_run.py` and `lanes.py open` refuse in the moved tree, which is right; `lanes.py finish`, `tickets.py close` and the checks must work.
- The landing runs `lanes.py finish` with the old settings before the merge and the new ones after it. Try that on a copy: one finish from start to end on a project whose lane is the move.
- The main checkout has ignored files in `.sdlc/`. They must stay out of `git status` right after the merge, before any command has written there.
- For every role that reads this: write full absolute paths, literally, in every Bash call; no relative paths, no `~`, no shell variable that stands for a path.
- Run it with no other lane open. Do not run `--finish` in this repository: the maintainer decides when.
- Files: `plugins/sdlc/scripts/onboard.py`, `plugins/sdlc/scripts/traces/detectors/hygiene.py`, `plugins/sdlc/scripts/settings_check.py`, `plugins/sdlc/scripts/check_select.py`, `plugins/sdlc/skills/onboard/**`, `.sdlc/**`, `AGENTS.md`, `.gitignore`, `docs/work/CONTEXT.md`, `docs/work/by-hand.md`, `docs/work/gate-ledger.jsonl`, `docs/README.md`, `docs/references/maintainer-guide.md`, `docs/references/glossary.md`, `docs/references/claude-hooks.md`, `docs/specs/sdlc/**`, `docs/specs/ticket-stages/design.md`, `docs/specs/repo-onboarding/**`, `docs/specs/doc-standards/work-items.md`
- Shared: `changelog.d/**`, `plugins/sdlc/AGENTS.md`, `docs/references/sdlc-internals.md`
