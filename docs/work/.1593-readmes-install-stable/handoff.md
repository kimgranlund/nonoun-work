---
id: T-1593
issue: 1191
title: "repository: the plugin READMEs install the released version"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A person who follows the README of one plugin gets the released version.

## Intent
- Do: Change the install lines of the plugin READMEs so that they use the branch `stable`, and give `code-projects` install lines of its own.
- Non-goals: A README for a plugin that has none; a change to the root README; a copy of its text about switching from a folder install.
- Done when: the criteria below hold.

## Context
Since 31 December installs follow the branch `stable`, which moves only at a release. The root `README.md` says so. `plugins/brand-design/README.md` and `plugins/rsi/README.md` still say `/plugin marketplace add kimgranlund/nonoun-work`, which follows the newest state of main. `plugins/code-projects/README.md` has no install line, and `claude plugin validate` advises one.

## Acceptance criteria
- [ ] 1. Each of the three READMEs has the two commands for Claude Code and the two for Codex, with its own plugin name, and one link to the Install part of the root README for everything else.
- [ ] 2. A repository check goes red when a plugin README names this marketplace without `stable`. One case shows it. The check runs in a job that exists already.
- [ ] 3. `git grep` finds no other shipped text that adds this marketplace without `stable`. The report lists what was looked at.
- [ ] 4. The commands were run once in a scratch home folder for one of the three plugins, in each host that is available. A host that is not available is named.

## Constraints
- Files: `plugins/brand-design/README.md`, `plugins/rsi/README.md`, `plugins/code-projects/README.md`, `scripts/check-packaging.py`
- Shared: `changelog.d/**`, `plugins/code-projects/changelog.d/**`

## Outcome

2026-12-31 · lane: full L1 · verdict: closed by reason (T-1593: Read in full, joined with twelve others, and green in 178 jobs and 27 design checks. Commit 668afdb758bff16dfea338153faba503208a313a is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
