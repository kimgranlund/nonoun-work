---
id: T-1372
issue: 752
title: "design: ui-design-system presses every control in the guide"
type: feature        # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1371]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-28
branch: lane/T-1372-t1372
worktree: .worktrees/T-1372-t1372
---

## Goal
Ui-design-system presses every control in the guide.

## Intent
- Do: a mode that activates each control of the guide's examples and reports those where nothing happens.
- Non-goals: judging whether the right thing happened; testing the product's features.
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/skill-improvements.md`, accepted on 2026-12-27. Source: #738. Two projects reported it: a "show" key in a password field that did nothing and stood in no component, and an undo button that looked available and refused.

## Acceptance criteria
- [ ] 1. It finds the controls of a page without a list, activates each by pointer and by keyboard, and compares the page, the focus and the accessibility tree before and after.
- [ ] 2. The output separates: reacted, nothing changed, looks available but refuses, illustration only. "Illustration only" needs a mark in the page.
- [ ] 3. Navigation, downloads and requests are blocked and reported as a reaction. A control is tried from a fresh page, so one does not change the next. Accepted gap (maintainer, 2026-12-28): WebKit does not send a local address through the proxy that blocks at the network, so there only the blocks inside the page hold; the report says so at its top, and a download that got out is never called blocked. In Chromium and Firefox none of these reaches a server after the press; the list is closed (maintainer, 2026-12-28): page changes, downloads, web requests, WebSockets and WebRTC. The report says that any other way out was not looked at.
- [ ] 4. The text says that a reaction is no proof of the right reaction.
- [ ] 5. Fixture and tests: a dead key, a refusing button, a working one, a marked illustration, a link. Each class is red when its rule is removed.

## Constraints
- The skill works beside what a project already has: it reads the project's own list or check where there is one, and it says what it did not look at.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/ui-design-system/**`
- Shared: `changelog.d/**`, `plugins/design/AGENTS.md`
