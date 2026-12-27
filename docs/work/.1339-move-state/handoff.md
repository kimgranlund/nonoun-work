---
id: T-1339
issue: 712
title: "sdlc: onboard moves a project out of the .sdlc folder"
type: feature        # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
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

## Outcome

2026-12-26 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 7533e0ab97d8
- Changed: see commits
- Commits: 8be7e53 T-1339: a test for a higher plugin_min in the settings block; 90baaed T-1339: onboard moves a project out of the .sdlc folder, and this repository is moved; 3d90290 T-1339: record lane T-1339-t1339
- Check: 1 preview prints every move and changes nothing; a second apply changes nothing: pass
- Check: 2 refuses while a lane, a run or an unread message is open, and names it: pass
- Check: 3 tracked parts in their new place with the same content, hand-written lines included; ignored file...: pass
- Check: 4 config holds only `plugin_min:`; the last version refuses a role and a lane; `--finish` removes i...: pass
- Check: 5 a run stopped after any step can be started again and ends in the same state: pass
- Check: 6 this repository is moved: block at most 1,500 bytes, `gate_files:` coverage kept, `check.sh --cha...: pass
- Check: 7 docs that describe this repository's own `.sdlc/` files name their new places; search and result ...: pass
- Check: 8 changelog says how to move and when to run `--finish`: pass
- Deviation: loosened check approved: user, 2026-12-26: "Approve it (Recommended)", asked with this exact result: with main old scripts 75 of 76 jobs pass and only check.py fails, because the old onboard.py lacks the command move-state (gate.log line 3852: "1 of 76 jobs failed, first check.py"; the quoted line "FAIL out of order" is the expected output of a negative control in a job that passes); the same answer covers the loosened line for skips.md: docs/work/1339-move-state/skips.md: records an approved time budget (121m of 120m), which raises this ticket's time ceiling (`plugins/sdlc/scripts/dispatch.py:1235`). The line quotes the user's approval; `loosened.py signs` on base and review sha is exit 0 `no sign`.
- Deviation: loosened check approved: user, 2026-12-26: "Approve it (Recommended)", asked with this exact result: with main old scripts 75 of 76 jobs pass and only check.py fails, because the old onboard.py lacks the command move-state (gate.log line 3852: "1 of 76 jobs failed, first check.py"; the quoted line "FAIL out of order" is the expected output of a negative control in a job that passes); the same answer covers the loosened line for skips.md: gate files: plugins/sdlc/scripts/onboard.py, plugins/sdlc/scripts/settings_check.py: main's own checks refused the change
- Follow-up: fix-now: docs/work/CONTEXT.md:3 the two moved "Other records" lines 3 and 4... -> notes.md
- Follow-up: fix-now: docs/assets/schemas/ticket.json:81 still says the area: names are... -> notes.md
- Follow-up: note: docs/layout.md:24 names .sdlc/config in a past-tense sentence about... -> notes.md
- Follow-up: decide: the landing can write one line to the old .sdlc/gate-ledger.jsonl... -> notes.md
- Follow-up: note: 1339-solo-L2.md says both gate_files: lists are in gate-files.txt... -> notes.md
- Follow-up: note: the constraint "one lanes.py finish from start to end on a project... -> notes.md
