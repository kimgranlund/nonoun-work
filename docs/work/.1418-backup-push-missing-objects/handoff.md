---
id: T-1418
issue: 809
title: "sdlc: explain the backup push that missed objects"
type: spike           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-28
---

## Goal
We know why a backup push once failed, or what the next one would tell us.

## Intent
- Do: look for the cause for a short time, and make the push keep its full error text.
- Non-goals: a repair without a cause.
- Done when: the criteria below hold.

## Context
The maintainer chose "Ticket it" for learning 9 on the What shipped page on 2026-12-28. The push of v1.0.62 to the backup failed with "missing necessary objects", and the second try worked. A guess: it ran beside a git cleanup or a second push.

## Acceptance criteria
- [ ] 1. At most two hours of work. The report names the cause, or what was tried.
- [ ] 2. A failed backup push keeps git's whole message, the commit and what else ran in the repository at that moment, and is tried once more. A case shows both.

## Constraints
- Files: `plugins/sdlc/scripts/lane_landing.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Built by codex in PR #859, checked by nonoun-author at 13d03112f, merged with 5e95ab854. Tried against a remote that works, one that always fails and one that fails once. All three behave as described. I added a permanent case for the second try, because none was there. It is red with the old code.) · verifier: none · base: none
- Changed: see commits
- Commits: none
