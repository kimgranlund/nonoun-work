---
id: T-1376
issue: 756
title: "design: ui-geometry computes every size again from the project's rule"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: [T-1375]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-28
branch: lane/T-1376-t1376
worktree: .worktrees/T-1376-t1376
---

## Goal
Ui-geometry computes every size again from the project's rule.

## Intent
- Do: a check that reads the project's written rule and its sizes, computes each size and names those that do not follow.
- Non-goals: proposing a new system (`fit.mjs` does that); changing values.
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/skill-improvements.md`, accepted on 2026-12-27. Source: #741. Asked for by an owner. 7 of 9 projects compute lengths from a formula already, and the gap is usually spacing: 22 values without a name in one project. In another, 26 line heights follow a second rule.

## Acceptance criteria
- [ ] 1. The rule is data: a unit, and per role a formula in a small safe form without code execution. Rounding is part of the rule.
- [ ] 2. The output lists: follows, differs with both values, accepted with a reason, and sizes in use that no rule covers.
- [ ] 3. When the project has no rule, the skill proposes one from the sizes in use, marked as a proposal, and says how many sizes it explains.
- [ ] 4. The text says that a size can follow the rule and still be too small to read.
- [ ] 5. Tests with a second rule for line heights, a rounding fault and a formula that is not allowed, each red alone.

## Constraints
- The skill works beside what a project already has: it reads the project's own list or check where there is one, and it says what it did not look at.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/ui-geometry/**`
- Shared: `changelog.d/**`, `plugins/design/AGENTS.md`

## Outcome

2026-12-28 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: fcdc58d9b51f
- Changed: see commits
- Commits: ce9a455 T-1376: record lane T-1376-t1376
- Check: 1 The rule is data: a unit, and per role a formula in a small safe form without code execution. Rou...: pass
- Check: 2 The output lists: follows, differs with both values, accepted with a reason, and sizes in use tha...: pass
- Check: 3 When the project has no rule, the skill proposes one from the sizes in use, marked as a proposal,...: pass
- Check: 4 The text says that a size can follow the rule and still be too small to read: pass
- Check: 5 Tests with a second rule for line heights, a rounding fault and a formula that is not allowed, ea...: pass
- Follow-up: decide: plugins/design/skills/ui-geometry/scripts/rule.mjs:63 a round.to of... -> notes.md
- Follow-up: note: plugins/design/skills/ui-geometry/scripts/rule.mjs:204 --json... -> notes.md
- Follow-up: note: .sdlc/runtime/tasks/1376-geometry-one-rule/1376-solo-L2.md:27 the... -> notes.md
