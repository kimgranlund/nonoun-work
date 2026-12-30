---
id: T-1558
issue: 1117
title: "context: the new skill cross-repo-review compares several repositories on one topic"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
Somebody with several repositories learns where they differ, which differences were chosen on purpose, and what is worth sharing.

## Intent
- Do: Bring the skill of #1085 into the context plugin, with its changelog entry.
- Non-goals: A change to any reviewed repository; a run on real repositories as part of this ticket; other changes to the context plugin.
- Done when: the criteria below hold.

## Context
#1085 was built by another Claude session. On 2026-12-30 the maintainer was asked whether it should ship and answered: "Yes, merge it (Recommended)". That covers the merge, not a release.

## Acceptance criteria
- [ ] 1. The skill is on main as reviewed at `97b2bbe2853b73cfe84410cac97d0c554cce6e7a`, and its tests pass in the check of the batch.
- [ ] 2. It has two positive prompts and one near miss for routing, and its description stays within the limit of the plugin.
- [ ] 3. The context plugin has a changelog entry, and the overview of the skills names it.

## Constraints
- Files: `plugins/context/skills/cross-repo-review/**`, `plugins/context/AGENTS.md`, `scripts/context_review_probes.json`
- Shared: `plugins/context/changelog.d/**`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (PR #1085 at 97b2bbe28, read in full, merged with 754c3687e after the long check of batch 5. The maintainer approved the merge.) · verifier: none · base: none
- Changed: see commits
- Commits: none
