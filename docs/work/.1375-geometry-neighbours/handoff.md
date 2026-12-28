---
id: T-1375
issue: 755
title: "design: ui-geometry checks a length against its neighbour"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1374]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-28
branch: lane/T-1375-t1375
worktree: .worktrees/T-1375-t1375
---

## Goal
Ui-geometry checks a length against its neighbour.

## Intent
- Do: named relations between two parts of a page, checked on what is shown.
- Non-goals: a general layout linter; single values (they are checked today).
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/skill-improvements.md`, accepted on 2026-12-27. Source: #741. Four of 9 projects: "each length was legal by itself". Cases: a list that is rounder than the field that opens it, two texts that start 2 px apart, an inner corner computed from an unrounded number.

## Acceptance criteria
- [ ] 1. Relations: inner corner fits the outer one, same left or right edge, same text baseline, same height, minimum distance, minimum size. Each has a tolerance that the project can set.
- [ ] 2. Pairs are named in a small file. Without one, the command proposes pairs from the page and marks them as proposals. It writes nothing without being asked.
- [ ] 3. It checks under the conditions of T-1374 too. A pair that does not exist under one condition is printed as "not there", not as fine.
- [ ] 4. Fixture and tests with the three cases from Context. Each relation is red alone when its rule is removed, and a wrong tolerance is red.

## Constraints
- The skill works beside what a project already has: it reads the project's own list or check where there is one, and it says what it did not look at.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/ui-geometry/**`
- Shared: `changelog.d/**`, `plugins/design/AGENTS.md`

## Outcome

2026-12-28 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 4ac70cebc26b
- Changed: see commits
- Commits: 28584a4 T-1375: record lane T-1375-t1375
- Check: 1 Relations with a tolerance the project can set: pass
- Check: 2 Pairs in a small file; without one, proposals only and nothing written: pass
- Check: 3 Checks under the T-1374 conditions; a missing pair is "not there", not fine: pass
- Check: 4 Fixture and tests with the three cases; each relation red alone without its rule; a wrong toleran...: pass
- Follow-up: fix-now: plugins/design/skills/ui-geometry/scripts/neighbours.mjs:198 run... -> notes.md
- Follow-up: note: plugins/design/skills/ui-geometry/scripts/neighbours.mjs:84 the... -> notes.md
- Follow-up: note: plugins/design/skills/ui-geometry/scripts/check-conditions-browser.... -> notes.md
- Follow-up: note: plugins/design/skills/ui-geometry/references/neighbours.md the... -> notes.md
