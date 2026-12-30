---
id: T-1426
issue: 817
title: "sdlc: a session finds the form for pull request messages by itself"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-28
---

## Goal
A session that has the sdlc plugin finds the form for a review request or a handover on a pull request without being told.

## Intent
- Do: one short pointer where such a session already looks, and one missing refusal in the form.
- Non-goals: a new skill; posting to GitHub.
- Done when: the criteria below hold.

## Context
Found by the independent check of T-1389. `plugins/sdlc/references/pull-request-messages.md` is linked only from the maintainer pages, so an installed session does not meet it. The same check found that a form value may hold the invisible characters that reverse the reading direction, so a line can look different from what it says.

## Acceptance criteria
- [ ] 1. A skill or an agent text that an installed session reads names the page and says when to use it. The text limits hold.
- [ ] 2. A form with an invisible direction character is refused, with a test that is red without the rule.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/messages.py`, `plugins/sdlc/references/pull-request-messages.md`, `plugins/sdlc/skills/**`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Pull request #830, commit 479559e02, passed the independent check named there, and is on main in b70f5e2ce. The merged tree passed 134 fast and 29 design checks.) · verifier: none · base: none
- Changed: see commits
- Commits: none
