---
id: T-1381
issue: 761
title: "design: explore-variants hands over a choice with checks and a record"
type: feature        # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-27
branch: lane/T-1381-t1381
worktree: ../nonoun-work.wt/T-1381-t1381
---

## Goal
Explore-variants hands over a choice with checks and a record.

## Intent
- Do: the hand-over after "Build it", and two changed rules.
- Non-goals: building the product; a new page layout.
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/skill-improvements.md`, accepted on 2026-12-27. Source: #733. Wanted first by 6 of 11. Cases: a preview that looped hid that the sequence needed an ending; a record gave the person credit for more than they were asked, in four places. Today `build` hands over "a short spec". The maintainer also decided: a variant the agent believes is wrong no longer earns a place, and the recommendation is shown only after the person has marked.

## Acceptance criteria
- [ ] 1. The hand-over holds a list of cases taken from the page: ordinary content, crowded, the ending, and each step of the shared control, each with the expected result and how to see it. It uses the form of the project's own tests where there is one.
- [ ] 2. It holds a record with the question as asked, the person's words unchanged, what the builder decided alone, what the choice depends on, and what would reopen it. "Not judged" is kept apart from "rejected".
- [ ] 3. After the build, the steps compare the finished work with the list and report each case as fits, differs or not tried.
- [ ] 4. The rule that a wrong variant still earns its place is gone. Every variant must be one the agent would defend.
- [ ] 5. The page keeps the recommendation closed until the person opens it, the chat reply says that it is there and does not state it, and the template does it that way.
- [ ] 6. `references/combine.md` or a new reference holds one complete worked example. A fresh reader applied the text to a saved answer, and the run is in the report.

## Constraints
- The skill works beside what a project already has: it reads the project's own list or check where there is one, and it says what it did not look at.
- `SKILL.md` has 17,643 of at most 18,000 characters: move the text about building into a reference and keep every rule that stays. Leave the parts between the `page-kit` marks unchanged.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/explore-variants/**`
- Shared: `changelog.d/**`, `plugins/design/AGENTS.md`
