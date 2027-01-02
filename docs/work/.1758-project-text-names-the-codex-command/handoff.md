---
id: T-1758
issue: 1524
title: "sdlc: the text that onboarding writes names the command for Codex too"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-02
---

## Goal
A Codex user who reads the instructions in a project finds a command that works there.

## Intent
- Do: Say in the written text which command is for Claude Code and which one is for Codex, and that a saved mode exists in Claude Code only.
- Non-goals: A new mode for Codex; a change to the frozen first template; rewriting projects that are set up already.
- Done when: the criteria below hold.

## Context
The trial of T-1751 (#1504) found it: the instructions that `plugins/sdlc/scripts/onboard.py` writes into a project say to use `/sdlc:onboard` to choose a mode. In Codex that loads no guide, and the command is `$sdlc:onboard`. Only the text of `WORK_RECORDS` may get new wording. `ROOT_AGENTS_TEMPLATE` is frozen. Base on #1511 until it is in main. Put one short entry under "Change list entry" in the pull request when the guidance file of the plugin is outside your files. Name the exact command of a new test in the pull request when its list stands outside your files, and the maintainer adds it when joining. Files that a generator of this repository writes are in scope when your change makes them stale.

## Acceptance criteria
- [ ] 1. A project set up with `SDLC_BACKEND=codex` holds no command in its text that Codex does not know without the name of the host beside it.
- [ ] 2. A project that was set up before gets the new text when it is refreshed, and text of its owner stays.
- [ ] 3. The checks of older templates stay green, and the number of the template goes up only if its own rule asks for it.
- [ ] 4. A test is red on the text of today.

## Constraints
- Files: `plugins/sdlc/scripts/onboard.py`, `plugins/sdlc/skills/onboard/**`, `AGENTS.md`
- Shared: `changelog.d/**`

## Outcome

2027-01-02 · lane: full L2 · verdict: closed by reason (T-1758: Project instructions name the commands for Claude Code and for Codex. I moved "only when the user asks" back behind the command, because a test in steps.py looks for these words. Commit 106df65bc834083cf23cc7861442e62685094593 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
