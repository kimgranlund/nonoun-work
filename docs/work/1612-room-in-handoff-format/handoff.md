---
id: T-1612
issue: 1225
title: "sdlc: room again in the guide for handoffs"
type: chore           # feature | bug | chore | spike | idea
status: ready     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
The next rule for handoffs does not stop a landing.

## Intent
- Do: Move one part of `handoff-format` that only some readers need into a file beside it, as in T-1598.
- Non-goals: A change of any rule or template; shorter wording for its own sake; a change to a description.
- Done when: the criteria below hold.

## Context
A guide may hold 18,000 characters and this one has 17,550. Many roles read it before they write or check a handoff. Tools and tests also look for its text, so find those readers first.

## Acceptance criteria
- [ ] 1. The guide is below 16,500 characters.
- [ ] 2. The pull request lists every script, test, agent and guide that reads this file or names a part of it. None of them loses what it needs.
- [ ] 3. The part that moves is needed by one route only. The guide keeps one line that says when to read it.
- [ ] 4. A table shows each rule that moved with its old and its new place. No rule is lost or reworded, except for a link.
- [ ] 5. `steps.py lint` gives the same result for five existing handoffs of different sizes, and the generated agents are up to date.
- [ ] 6. A fresh reader with one task that needs the moved part finds it. The report says what was asked and what the reader opened.

## Constraints
- Files: `plugins/sdlc/skills/handoff-format/**`
- Shared: `changelog.d/**`
