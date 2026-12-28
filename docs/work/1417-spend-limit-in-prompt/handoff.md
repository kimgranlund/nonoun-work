---
id: T-1417
issue: 808
title: "sdlc: a role knows its spending limit before it starts"
type: feature        # feature | bug | chore | spike | idea
status: ready     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-28
---

## Goal
No role makes a paid call before it has read whether it may.

## Intent
- Do: a line in the prompt that `dispatch.py prepare` prints: no paid calls, or the limit that the ticket names.
- Non-goals: measuring what a role spends.
- Done when: the criteria below hold.

## Context
The maintainer chose "Ticket it" for learning 14 on the What shipped page on 2026-12-28. In 1.0.65 a checker made four paid live calls (at most $2.00) before the note that forbids them reached it. A note sent later is read only between its turns.

## Acceptance criteria
- [ ] 1. Every prompt for a role that can run commands has the line. Without a limit in the ticket it says "no paid calls".
- [ ] 2. A ticket names a limit in one fixed line of its Constraints, and the prompt repeats it. Cases for both, and for a line that cannot be read.
- [ ] 3. The handoff format describes the line.

## Constraints
- Files: `plugins/sdlc/scripts/dispatch.py`, `plugins/sdlc/skills/handoff-format/**`
- Shared: `changelog.d/**`
