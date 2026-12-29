---
id: T-1441
issue: 879
title: "design: a browser test of ui-design-system counts only its own requests"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
A case of `press-probe.mjs` fails only for what its own page did.

## Intent
- Do: count the requests of each case apart from those of the case that runs beside it.
- Non-goals: a change to `press.mjs`; running the cases one after the other.
- Done when: the criteria below hold.

## Context
The browser suite of release 1.0.96 was red once, in "where WebKit goes past the proxy" with Chromium: `637 !== 620`. Two cases run at the same time and share the list `hits`. The last part of this case compares the length of the whole list before and after, so it counted 17 requests of its neighbour. Alone it passed three times out of three. The other cases that read `hits` filter by address, and some of them may share an address.

## Acceptance criteria
- [ ] 1. Each case that reads `hits` sees only the requests of its own page, or filters by an address that no other case uses. The report lists every place with its reason.
- [ ] 2. A case planted beside it that sends requests all the time does not change the result. With the old comparison the result is red.
- [ ] 3. A real request to `/out/own` in that part is still found. A planted one is red.
- [ ] 4. The whole file passes in the browsers that the machine has. The report names them.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/ui-design-system/scripts/press-probe.mjs`
- Shared: `plugins/design/changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Built by codex in PR #887, checked by nonoun-author at 5f755547a, merged with 9b53d8808. Read in full. The press test passes 40 of 40 in Chromium, Firefox and WebKit here. Separate ports are a better answer than the filter by address that I had put in.) · verifier: none · base: none
- Changed: see commits
- Commits: none
