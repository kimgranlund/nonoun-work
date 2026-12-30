---
id: T-1525
issue: 1036
title: "dev-tools: the check for plugins of both hosts refuses a version that is no text"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A plugin author sees a wrong version before the other host does.

## Intent
- Do: check the type of each version that is given, apart from the comparison of the two.
- Non-goals: a version where none is required, a rule for the form of numbers.
- Done when: the criteria below hold.

## Context
Found by codex and replayed by nonoun-author on a Mac on 2026-12-30: `validate_cross_harness.py` exits 0 for a plugin whose two manifests both have `"version": []`.

## Acceptance criteria
- [ ] 1. A list, a number, an object, `null` and an empty text are refused, each with the file and the field.
- [ ] 2. The same text in both passes, two different texts still fail, and no version where it is optional still passes.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/dev-tools/skills/author-cross-harness-plugins/scripts/validate_cross_harness.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1525: An empty version, or one that is no text, is named with its file. The joined batch of 21 passed 172 selected checks and 89 checks of the design gate on the Mac. Commit 1336a2f19f9ea99debb8e169f420bbc73c554501 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
