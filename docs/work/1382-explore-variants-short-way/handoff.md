---
id: T-1382
issue: 762
title: "design: explore-variants has a short way and stays within what the product can do"
type: feature        # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1381]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-28
branch: lane/T-1382-t1382
worktree: .worktrees/T-1382-t1382
---

## Goal
Explore-variants has a short way and stays within what the product can do.

## Intent
- Do: a route for small questions, and steps for real parts and limits.
- Non-goals: a second page tool.
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/skill-improvements.md`, accepted on 2026-12-27. Source: #733. Wanted first by 3 and by 2 of 11. In one project 87 of 91 questions had two or three answers and were settled in the chat. A proposed "a little lighter" did not exist in the project's steps.

## Acceptance criteria
- [ ] 1. The skill first decides between the short way and the page, by the number of answers, whether they must be operated, and what a wrong choice costs. It says which way it took.
- [ ] 2. The short way: two or three answers with real parts of the project, shown in one small picture or page without a form, answered with a letter, and recorded in three lines in the form of the hand-over.
- [ ] 3. Before drawing, the agent reads the project's rules and parts and marks on the page what a variant would need that the project forbids or does not have. With no rules found, the page says so.
- [ ] 4. The page lists every place that the choice will reach, and those it does not show.
- [ ] 5. The example that all variants share holds ordinary content as well as the hard case.
- [ ] 6. A fresh reader took the right way for three small and two large questions. The run is in the report.

## Constraints
- The skill works beside what a project already has: it reads the project's own list or check where there is one, and it says what it did not look at.
- `SKILL.md` stays within 18,000 characters.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/explore-variants/**`
- Shared: `changelog.d/**`, `plugins/design/AGENTS.md`
