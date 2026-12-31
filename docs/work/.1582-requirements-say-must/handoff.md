---
id: T-1582
issue: 1161
title: "context: context-system writes requirements with MUST"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A project that starts from the template of context-system writes requirements that people and agents read the same way.

## Intent
- Do: Build issue #1124: the template and the examples use MUST instead of shall.
- Non-goals: Rewriting rules in other skills or projects, a new linter rule, a change in what an existing project's own `rules.json` gives.
- Done when: the criteria below hold.

## Context
The maintainer chose MUST for new and edited rules in all projects on 30 December 2026. Issue #1124 lists the places. Read it as the request and this ticket as the scope.

## Acceptance criteria
- [ ] 1. `templates/rules.json` uses MUST in all sentence patterns and in the fix text of the banned word should. A new project made from it passes with MUST, and should is still refused.
- [ ] 2. A project whose own `rules.json` uses shall gives the same findings and exit status as before, shown by a test that compares both.
- [ ] 3. The guide says in at most two sentences that shall comes from EARS, and that a project which already uses it consistently may keep it: one word for each project.
- [ ] 4. A short note says how to move an existing project: new and edited rules first, no rewrite of all of them at once.
- [ ] 5. `git grep -nwi shall plugins/context/skills/context-system` finds only those two sentences, the test for older projects, the trigger prompts and the words that a script must recognize in older texts, such as in `scripts/lost_rules.py`. The report lists what is left.
- [ ] 6. Every example in the guide was run through `scripts/lint_cnl.py` with the result it claims.

## Constraints
- Files: `plugins/context/skills/context-system/**`
- Shared: `plugins/context/changelog.d/**`

## Outcome

2026-12-31 · lane: full L1 · verdict: closed by reason (T-1582: Read in full; a project with shall in its own rules.json keeps the same findings and exit status. Commit 5eebfb292f5f5f2c15309215cde0928f43c6612a is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
