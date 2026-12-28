---
id: T-1414
issue: 805
title: "repository: an install follows the release, not the newest state"
type: feature        # feature | bug | chore | spike | idea
status: ready     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-28
---

## Goal
An install with a version number holds the files of that release.

## Intent
- Do: find out what each host allows, propose the way, and build it after the maintainer has chosen.
- Non-goals: two marketplaces to maintain by hand.
- Done when: the criteria below hold.

## Context
The maintainer chose "Ticket it" for learning 39 on the What shipped page on 2026-12-28. Two installs of design 0.19.0 were compared: 62 MB from the tag, 113 MB from main. The marketplace entry points at the repository. Cloud threads start from the default branch and need main (maintainer decision 2026-12-11).

## Acceptance criteria
- [ ] 1. The report says for Claude Code and Codex, with the page it comes from, whether an entry can name a tag or a branch and how an update then works.
- [ ] 2. Options with their cost for the person who installs, among them a branch that moves only at a release. The maintainer chooses before the build.
- [ ] 3. After the build an install made between two releases equals the last tag, compared file by file.
- [ ] 4. A person who has it installed already keeps getting updates, or is told in the release report what to do.

## Constraints
- Files: `.claude-plugin/marketplace.json`, `.agents/plugins/marketplace.json`, `README.md`
- Shared: `changelog.d/**`
