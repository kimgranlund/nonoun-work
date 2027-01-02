---
id: T-1755
issue: 1508
title: "journey: a messy repository gets an order that a new agent can follow"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-02
---

## Goal
A new agent finds its way in a repository that was a mess before.

## Intent
- Do: Start with a made-up repository: three guides that contradict each other, one word with two meanings and a folder of loose notes. Go through repo-organization, context-system and claude-code-projects, and write down each handover.
- Non-goals: A new guide; moving files in a real repository; paid calls.
- Done when: the criteria below hold.

## Context
The guides were tried one at a time. Here the question is whether the result of one is what the next one needs. Use programs in place of agents, so that it costs nothing. Work in a temporary folder. Put one short entry under "Change list entry" in the pull request when the guidance file of the plugin is outside your files. Name the exact command of a new test in the pull request when its list stands outside your files, and the maintainer adds it when joining.

## Acceptance criteria
- [ ] 1. The pull request lists each handover from one guide to the next: what was handed on, what was missing, and what you had to guess.
- [ ] 2. Nothing was asked twice, and no decision of an earlier step got lost or was changed without a word.
- [ ] 3. Small faults in the named files are repaired. Larger ones are described, and the maintainer files them.
- [ ] 4. A second run by a fresh session reaches the end. What it still had to guess is listed.
- [ ] 5. No `SKILL.md` is longer than before, or the pull request says what the added lines prevent.
- [ ] 6. A fresh session answers three questions about the repository before and after. The pull request shows both answers and the files that were read.

## Constraints
- Files: `plugins/dev-tools/skills/repo-organization/**`, `plugins/dev-tools/skills/claude-code-projects/**`, `plugins/context/skills/context-system/**`
- Shared: `changelog.d/**`, `plugins/context/changelog.d/**`

## Outcome

2027-01-02 · lane: full L3 · verdict: closed by reason (T-1755: Cloud setup keeps earlier decisions and detects a missing or empty shared entry. Commit 18a94fa837e700b5aa968aeefc098eaaf0c3c4e0 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
