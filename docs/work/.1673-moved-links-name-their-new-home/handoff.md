---
id: T-1673
issue: 1348
title: "repository: links that moved for good name their new home"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-01
---

## Goal
A reader who follows a source in our texts reaches it without a detour, and the next look at the links shows only new moves.

## Intent
- Do: Run `python3 scripts/outside-links.py`, and change each link under `moved for good` to the address it ends at, after you read that the page still says what our text cites it for.
- Non-goals: A change of what our text claims; links that only refuse automatic readers; the public pages of other projects, whose owner decides.
- Done when: the criteria below hold.

## Context
On 1 January the list had 25 moved links and none gone. One of them, https://kimgranlund.github.io/affine-ui/, sits in an example that is copied from another project: change it only if the file says it may be edited here.

## Acceptance criteria
- [ ] 1. The pull request lists old address, new address and whether the page still holds the cited statement.
- [ ] 2. An address with a visitor number or another tracking part is written without it.
- [ ] 3. A second run of the command lists no moved link, or names the reason for each one left.
- [ ] 4. A copied or generated file is changed at its source and made again, never by hand.

## Constraints
- Files: `plugins/**/references/**`, `plugins/design/skills/ui-frameworks/docs/checks.md`, `plugins/design/skills/ui-docs-site/**`
- Shared: `changelog.d/**`, `plugins/*/changelog.d/**`

## Outcome

2027-01-02 · lane: full L1 · verdict: closed by reason (T-1673: The change was read, and the long check of the joined batch is green on the Mac. Commit 6d7048e4df0d1ae1f5a8598065feac69d5920b64 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
