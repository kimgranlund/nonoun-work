---
id: T-1413
issue: 804
title: "sdlc: find out whether rule proofs reduced the number of checks"
type: spike           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-28
---

## Goal
We know from numbers whether the rule of 1.0.84 is enough.

## Intent
- Do: count the independent checks per ticket before and since 1.0.84, and why each first check failed.
- Non-goals: a new rule. The unproven-rules ticket covers the tool.
- Done when: the criteria below hold.

## Context
The maintainer chose "Ticket it" for learning 41 on the What shipped page on 2026-12-28. T-1257 and T-1259 needed five and six checks. Since T-1271 (#635) a builder shows for each new rule that a case fails without it. The maintainer noted "sounds good" on that rule.

## Acceptance criteria
- [ ] 1. A table: checks per ticket before and since 1.0.84, from the run records, with the number of tickets.
- [ ] 2. Each failed first check since then has its reason in a few words, and whether a rule proof was missing.
- [ ] 3. One recommendation: keep, change or drop the rule.

## Constraints
- Files: `docs/reports/`
- Shared: `docs/README.md`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (docs/reports/2026-12-30-checks-per-ticket.md: table before and since 1.0.84 (1.12 against 1.70 checks), the reason of each of the 38 failed first checks, one recommendation) · verifier: none · base: none
- Changed: see commits
- Commits: none
