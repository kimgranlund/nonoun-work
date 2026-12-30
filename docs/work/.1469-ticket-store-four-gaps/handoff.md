---
id: T-1469
issue: 935
title: "sdlc: four small gaps in the ticket script"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
A warning of the ticket script never sends a person the wrong way, and each rule for loose files has a case that bites.

## Intent
- Do: close the four gaps below.
- Non-goals: new commands; a change to the form of a ticket.
- Done when: the criteria below hold.

## Context
Rows 2281, 580, 2283 and 581 of `docs/reports/2026-12-30-open-notes-sdlc.md`, all in `plugins/sdlc/scripts/tickets.py`. (a) When the other tickets cannot be read, the warning about a claimed issue still advises `mark <n> free`, though another ticket may hold the issue. (b) `new <type> handoff` in a cloud session writes `drafts/handoff.md`, and then `check` takes the folder `drafts` for a ticket. (c) A release appends `; issue #1` to the end of a warning about another ticket. (d) The case for the folder `drafts` at the top of `.sdlc` stays green when the entry is removed, because it runs in the other layout.

## Acceptance criteria
- [ ] 1. When the other tickets cannot be read, the warning says so and does not advise to free the issue.
- [ ] 2. A draft with the slug `handoff` is refused or gets another file name, and `check` and `drafts --apply` work after it.
- [ ] 3. The issue number stands in the line of its own ticket, never at the end of a warning about another one.
- [ ] 4. Removing `drafts` from the list of allowed entries turns a case red in the flat layout.
- [ ] 5. Each of the four has a case that is red with the code of today.

## Constraints
docs/reports/2026-12-30-open-notes-rest.md- Files: `plugins/sdlc/scripts/tickets.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L2 · verdict: closed by reason (Built by codex in PR #940, checked by nonoun-author at 83e651c5f, merged with c70ee9019. Read in full, the risky parts tried.) · verifier: none · base: none
- Changed: see commits
- Commits: none
