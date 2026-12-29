---
id: T-1412
issue: 803
title: "sdlc: the ticket_issues tests run in parts, side by side"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-28
---

## Goal
One group of tests no longer sets how long every full check takes.

## Intent
- Do: split the cases of `ticket_issues` into parts of about equal time, as the `lanes` tests are.
- Non-goals: removing cases; changing what they check.
- Done when: the criteria below hold.

## Context
The maintainer chose "Ticket it" for learning 45 on the What shipped page on 2026-12-28. 750 s alone and 1,092 s of the 1,092 s full check of 1.0.84. In the full check of 1.0.94 it was again the last job, with 3,476 s of 3,476 s. The six `lanes` parts follow with 2,195 to 3,210 s.

## Acceptance criteria
- [ ] 1. The same cases run as before: their names are listed before and after, and none is missing or runs twice.
- [ ] 2. The longest part takes at most half of the time of today, both measured alone on the same computer.
- [ ] 3. A new case without a part is red.

## Constraints
- Files: `plugins/sdlc/scripts/ticket_issues.py`, `plugins/sdlc/scripts/shards.py`, `plugins/sdlc/scripts/check.sh`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L2 · verdict: closed by reason (Built by codex in PR #835, checked by nonoun-author at 4d16e93bc, merged with 5e95ab854. The seven parts hold 136 of 136 cases, each once. The longest part takes 550 s alone here, and the limit was 554 s. The list of jobs for a changed reference page now names the parts through their owner. That is my addition.) · verifier: none · base: none
- Changed: see commits
- Commits: none
