---
id: T-1410
issue: 801
title: "sdlc: a criterion names its limit"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-28
---

## Goal
A criterion that says "any" or "every" says where it ends.

## Intent
- Do: one sentence in the handoff format, and a hint of `steps.py lint` for a criterion with such a word and no limit.
- Non-goals: refusing a handoff over it.
- Done when: the criteria below hold.

## Context
The maintainer chose "Ticket it" for learning 56 on the What shipped page on 2026-12-28. A live test asked for a check on any relative link. Two independent checks rightly failed it over rare forms, for $2.59. With the forms in use named, the next build passed (`docs/planning/sdlc/write-areas.md`).

## Acceptance criteria
- [ ] 1. The handoff format shows one criterion without a limit and the same one with it.
- [ ] 2. `steps.py lint` prints a hint, not an error, for "any", "every" or "all" without a named list, number or place. Cases for both.
- [ ] 3. The number of hints on the tickets that are open now stands in the report, with how many of them were useful.

## Constraints
- Files: `plugins/sdlc/skills/handoff-format/**`, `plugins/sdlc/scripts/steps.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Pull request #832, commit d3b05d76d, passed the independent check named there, and is on main in b70f5e2ce. The merged tree passed 134 fast and 29 design checks.) · verifier: none · base: none
- Changed: see commits
- Commits: none
