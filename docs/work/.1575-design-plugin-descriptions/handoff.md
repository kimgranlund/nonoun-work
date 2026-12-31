---
id: T-1575
issue: 1148
title: "design: the plugin descriptions name every kind of work the plugin does"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A person who reads the plugin's description in the store or in the plugin list learns that it also does the newer kinds of work.

## Intent
- Do: Compare the descriptions of the design plugin on both hosts with its skills, and name what is missing in a few words.
- Non-goals: Other plugins, the skills' own descriptions, version numbers, a new check.
- Done when: the criteria below hold.

## Context
The description in both `plugin.json` files lists the kinds of work. It does not name documentation pages for a UI kit (`ui-docs-site`), and possibly other skills added since it was written.

## Acceptance criteria
- [ ] 1. The report has a table with one row per skill in `plugins/design/skills/`: the words in the description that cover it, or missing.
- [ ] 2. Every missing skill is covered by a few plain words, or the report says why it is left out.
- [ ] 3. Both `plugin.json` files and every generated or copied place that repeats the text agree. `python3 scripts/check-packaging.py` passes.
- [ ] 4. The description stays within the length limit that the packaging check or the host sets. The report names that limit and the length reached.

## Constraints
- Files: `plugins/design/.claude-plugin/plugin.json`, `plugins/design/.codex-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `.agents/plugins/marketplace.json`
- Shared: `plugins/design/changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1575: The descriptions cover all 23 skills on both hosts; the packaging check passed on the joined tree. Commit 0db7ac738da4db317e7373ebef98857b5dbaecb3 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
