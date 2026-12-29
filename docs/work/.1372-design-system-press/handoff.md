---
id: T-1372
issue: 752
title: "design: ui-design-system presses every control in the guide"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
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

## Outcome

2026-12-29 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: a7b9b017c8f3
- Changed: see commits
- Commits: 481b89d T-1372: the report names the closed list and that nothing else was looked at; d44491d T-1372: WebRTC is stopped, the WebKit gap follows from what the proxy saw; fd2e6e0 T-1372: the proxy test needs no network name; d6761b6 T-1372: block below the page with a proxy, name the WebKit gap
- Check: 1 Finds the controls without a list, activates each by pointer and keyboard, compares page, focus a...: pass
- Check: 2 Output separates reacted, nothing changed, refuses, illustration only, with a mark in the page: pass
- Check: 3 Navigation, downloads and requests are blocked and reported; fresh page per control; WebKit gap o...: pass
- Check: 4 The text says a reaction is no proof of the right reaction: pass
- Check: 5 Fixture and tests with a dead key, a refusing button, a working one, a marked illustration and a ...: pass
- Deviation: loosened check approved: kim: "Yes, and for the others too" (27 Dec): the same yes counts for every ticket up to 1.0.96 that is finished and only needs its check; the only loosened line is that time budget: `docs/work/1372-design-system-press/skips.md`: the 120m time budget no longer stops this ticket (approvals recorded up to 897m).
- Follow-up: fix-now: plugins/design/skills/ui-design-system/references/press.md:96: in... -> notes.md
- Follow-up: note: plugins/design/skills/ui-design-system/scripts/press.mjs and... -> notes.md
