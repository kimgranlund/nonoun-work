---
id: T-1425
issue: 816
title: "design: the ui-geometry rule check reports two kinds of wrong input clearly"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-28
---

## Goal
`rule.mjs` of `ui-geometry` names a wrong list or rule file instead of crashing or passing it.

## Repro
1. Give a list whose `limits` or `missing` is an object, such as `"limits": {"a": 1}`.
2. Give a rule with `"unit": "n/0"` and roles that do not use `u`.

## Expected
Both end with `cannot try`, what is wrong, and exit 2.

## Actual
The first ends in a TypeError with exit 1. The second prints `u Infinity` and `ALL FOLLOW OR ARE ACCEPTED`.

## Context
Found by the independent check of T-1376 (`scripts/rule.mjs`). The third point of the same check: `--json` without a rule holds no count of the explained sizes, while the text output does.

## Acceptance criteria
- [ ] 1. Both cases end with exit 2 and a sentence that names the wrong value. Each has a test that is red without the fix.
- [ ] 2. `--json` without a rule holds the count the text output prints.

## Constraints
The failing test lands before or with the fix, never after.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/ui-geometry/scripts/rule.mjs`, `plugins/design/skills/ui-geometry/scripts/rule.test.mjs`
- Shared: `plugins/design/changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Pull request #861, commit cef170cbc, passed the independent check named there, and is on main in b70f5e2ce. The merged tree passed 134 fast and 29 design checks.) · verifier: none · base: none
- Changed: see commits
- Commits: none
