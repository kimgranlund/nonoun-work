---
id: T-1686
issue: 1374
title: "design: two statements about the web say what their sources say today"
type: bug             # feature | bug | chore | spike | idea
status: ready     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-01
---

## Goal
A reader who relies on our notes about browser support does not plan for a limit that is gone.

## Intent
- Do: Bring the note about anchor positioning to what its source says today, and give the note about a slotted element followed by `::before` a source that holds it, or a small test, or take it out.
- Non-goals: A new component; a change to a kit that uses these features; other notes, except where they repeat one of these two.
- Done when: the criteria below hold.

## Context
The review of moved links (#1348) found both on 1 January. The source for anchor positioning now says newly available since December 2026, with Chrome 157, Firefox 162 and Safari 27. The MDN page on `::slotted` describes the selector and does not hold our claim.

## Acceptance criteria
- [ ] 1. Each of the two statements names a source that says it, with the date you read it.
- [ ] 2. Advice that rested on the old limit is brought in line, or the pull request says why it stays.
- [ ] 3. A generated file is made again from its source, and its check passes.
- [ ] 4. A search finds no other place that still says the old limit.

## Constraints
- Files: `plugins/design/skills/ui-interaction-dev/references/**`, `plugins/design/skills/ui-frameworks/docs/**`, `plugins/design/skills/ui-anatomy/references/**`
- Shared: `plugins/design/changelog.d/**`
