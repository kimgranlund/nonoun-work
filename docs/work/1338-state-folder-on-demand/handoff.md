---
id: T-1338
issue: 711
title: "sdlc: .sdlc holds no file in git and is made only when something is written"
type: feature        # feature | bug | chore | spike | idea
status: claimed        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1337]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-25
claimed_by: nonoun-author 2026-12-26
branch: lane/T-1338-t1338
worktree: ../nonoun-work.wt/T-1338-t1338
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A new project has no file in `.sdlc/` in git, and the folder appears on a machine only when a command has something to write.

## Intent
- Do: give each tracked part its new place, make the folder with its own ignore file on the first write, and stop writing the guidance files into it.
- Non-goals: moving existing projects (T-1339), the format of run records, the ticket folders themselves.
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/sdlc/state-folder.md`, accepted on 2026-12-25. Read "Decisions" and "Where each part goes" first. Today `tickets.py` writes `CONTEXT.md`, `INSTRUCTIONS.md` and `by-hand.md` (`write_router`), the mailbox commands write the guidance under `messages/`, and `fanout.py cover` appends to `gate-ledger.jsonl` and `settle --require-covered` reads it back with `git show`. `tickets.py check` and `docs_check.py` hold lists of what may lie at the top of the folder and fail on a missing router block. The managed block that `onboard.py` writes into `AGENTS.md` links `.sdlc/`.

## Acceptance criteria
- [ ] 1. In a new project, after `onboard setup --init`, a new, a claimed and a closed ticket, `git ls-files .sdlc` prints nothing and `git status` shows nothing from the folder, with no line for it in the project's `.gitignore`.
- [ ] 2. Commands that only read (`tickets.py list` and `check`, `lanes.py list`, `onboard.py check`) do not make the folder.
- [ ] 3. In a fresh clone of such a project `tickets.py check` and `docs_check.py` report no error, also with closed tickets that carry the old `router:` line.
- [ ] 4. `by-hand.md` lies in the ticket folder, and its commands work in a clone without the plugin: create, claim, release, close.
- [ ] 5. `fanout.py cover` and `settle --require-covered` work with the ledger in the ticket folder; a ledger that is there only in the old place is still read.
- [ ] 6. The managed block names the skill for ticket work and no path into the plugin or into `.sdlc/`. Its template number goes up, and `onboard setup` brings an older block up to date.
- [ ] 7. A project in the old layout passes its present selftests unchanged.
- [ ] 8. Every message of a script or hook that tells a person where a setting goes names the place that holds it: the block, or the old file. Left by T-1337: `changelog.py` (two), `solo_run.py`, `steps.py`, `lane_shared.read_areas`. A search shows there are no others.

## Constraints
- A lane has its own copy of the project: the folder is made in the place where each command writes today.
- The managed block gets shorter, not longer.
- This repository itself is not moved here (T-1339): its own `.sdlc/` files and `AGENTS.md` stay as they are, and its checks stay green with them.
- Files: `plugins/sdlc/scripts/**`, `plugins/sdlc/skills/**`, `plugins/sdlc/references/**`, `plugins/sdlc/agents/**`, `plugins/sdlc/adapters/codex/agents/**`, `plugins/sdlc/hooks/**`, `docs/references/glossary.md`, `docs/references/claude-hooks.md`, `docs/references/maintainer-guide.md`, `docs/specs/repo-onboarding/icm-layout.md`
- Shared: `changelog.d/**`, `plugins/sdlc/AGENTS.md`, `docs/references/sdlc-internals.md`
