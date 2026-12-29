---
id: T-1373
issue: 753
title: "design: ui-design-system asks what is missing against a list from outside"
type: feature        # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: [T-1372]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-29
branch: lane/T-1373-t1373
worktree: .worktrees/T-1373-t1373
---

## Goal
Ui-design-system asks what is missing against a list from outside.

## Intent
- Do: a step in the jobs "create" and "audit" that compares the project's parts with an outside list, and an order of work that starts with the sizes.
- Non-goals: a check that runs every day; building the missing parts; copying the list's documentation.
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/skill-improvements.md`, accepted on 2026-12-27. Source: #738. An owner asked for it: a comparison with Radix showed missing parts that none of the project's checks could show. The same owner wants the sizes put in order by a written rule before any component. Another project built 63 examples that its site never used, so a missing part is a question and not a task.

## Acceptance criteria
- [ ] 1. The skill asks once whether the project has its own baseline. If not, it offers the Radix primitives as the list of parts and its twelve colour steps as the jobs of a palette. The names were read from the official pages, with address and date.
- [ ] 2. The result is a table: part, present, missing on purpose with a reason, open. Nothing is created without a yes.
- [ ] 3. In "create", the scales come before components: raw values, then roles, then parts, each layer reading only the one below. For the calculation it points to `ui-geometry` by name.
- [ ] 4. For a small project it says that the list is probably too much, and stops at the parts the product uses.
- [ ] 5. A fresh reader who follows the text on a small example gets the table. The run is in the report.
- [ ] 6. `references/press.md` says that in WebKit on a local address a request from a shared worker also reaches the server and reads "nothing changed" (found by the last check of T-1372; words only, no change to the scripts).

## Constraints
- The skill works beside what a project already has: it reads the project's own list or check where there is one, and it says what it did not look at.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/ui-design-system/**`
- Shared: `changelog.d/**`, `plugins/design/AGENTS.md`
