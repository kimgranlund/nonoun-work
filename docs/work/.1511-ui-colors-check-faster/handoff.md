---
id: T-1511
issue: 1017
title: "design: the check of ui-colors takes half the time"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
The check of `ui-colors` runs in half the time and finds the same faults.

## Intent
- Do: `plugins/design/skills/ui-colors/scripts/check.mjs` and the way it makes its test systems.
- Non-goals: fewer cases, looser limits, a change of what the generator writes.
- Done when: the criteria below hold.

## Context
On 30 December `node scripts/check.mjs` took 330 s on a Mac with 20 cores. The next check of the design gate took 142 s, so this one alone decides how long the headless part takes. It generates many systems, one after another.

## Acceptance criteria
- [ ] 1. The report lists the ten steps that take the most time before the change, and says which systems are generated more than once.
- [ ] 2. A system with the same request is generated once. Systems that do not depend on each other are generated side by side, at most four at once and never more than the machine has cores.
- [ ] 3. The names of all cases and their results are the same before and after. The report has the comparison of both lists.
- [ ] 4. Five faults put into the generator, one at a time, are found by the same cases as before.
- [ ] 5. Before and after on the same idle machine, three runs each: at most half the time. If the machine cannot measure, say so. nonoun-author measures then.
- [ ] 6. A stopped run leaves no process and no folder behind.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/ui-colors/scripts/check.mjs` and its case files
- Shared: `plugins/design/changelog.d/**`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (Built by Codex in #1072, checked in batch 2; three before and after pairs on this Mac: 336 s to 97 s) · verifier: none · base: none
- Changed: see commits
- Commits: none
