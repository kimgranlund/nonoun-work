---
id: T-1374
issue: 754
title: "design: ui-geometry tries a page under difficult conditions"
type: feature        # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-27
branch: lane/T-1374-t1374
worktree: ../nonoun-work.wt/T-1374-t1374
---

## Goal
Ui-geometry tries a page under difficult conditions.

## Intent
- Do: one command that opens given pages under named conditions and prints the smallest case that fails.
- Non-goals: repairing the page; measuring colours; a login.
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/skill-improvements.md`, accepted on 2026-12-27. Source: #741. Wanted first by 7 of 9 projects. One tried text at 200 % for the first time to answer us, and 9 of 34 pages scrolled sideways. Another test had set the wrong width without noticing. `scripts/observe.mjs` and `scripts/collect.js` already read lengths from a page.

## Acceptance criteria
- [ ] 1. Conditions: narrow window, narrow container, text at 200 %, labels twice as long, a low window. The project can turn each off and add its own values.
- [ ] 2. Findings: sideways scrolling, clipped text, overlapping controls, a control outside the window that cannot be reached by scrolling, touch areas that meet. Each names the page, the element, the condition and the smallest failing size, found by narrowing down.
- [ ] 3. Every line prints the width, height and text size that the page really had, read back from the page. When the read value differs from the one asked for, the run fails.
- [ ] 4. It works with an address and nothing else. A page that did not open, or that shows a login, is reported and never counted as fine.
- [ ] 5. Exceptions name one element and one condition, with a reason, and stay in the output.
- [ ] 6. Offline fixture pages with one planted fault each and one page without a fault. Each finding is red alone when its rule is removed.

## Constraints
- The skill works beside what a project already has: it reads the project's own list or check where there is one, and it says what it did not look at.
- No new dependency: Playwright comes from the project. New tests must run in `node --test` without a browser, or skip with a printed reason, because the gate runs them everywhere.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/ui-geometry/**`
- Shared: `changelog.d/**`, `plugins/design/AGENTS.md`
