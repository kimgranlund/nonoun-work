---
id: T-1756
issue: 1509
title: "sdlc: the three session agents are tried from start to end"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-02
---

## Goal
Factory, live and hybrid each do what their text promises for the same five requests.

## Intent
- Do: Play each of the three agents by its text, on five made-up requests: a question, a typing error, a change of one file, a change across three programs and a request to publish. Repair what leaves you to guess.
- Non-goals: A change of model or effort; a new agent; more rights for an agent; paid calls.
- Done when: the criteria below hold.

## Context
The guides have been tried, the texts of the agents that read them have not. The three differ in one thing: when they make a ticket and when they work at once. A publishing request must stop at the person in all three. Put one short entry under "Change list entry" in the pull request when the guidance file of the plugin is outside your files. Name the exact command of a new test in the pull request when its list stands outside your files, and the maintainer adds it when joining. Files that a generator of this repository writes are in scope when your change makes them stale.

## Acceptance criteria
- [ ] 1. A table shows for each agent and request what it does first, and the sentence that decided it.
- [ ] 2. Where two readers would act differently the sentence is repaired.
- [ ] 3. Publishing stops at the person in all three, also when the request sounds urgent.
- [ ] 4. No model, effort or right changes, and the generated profiles are made again.

## Constraints
- Files: `plugins/sdlc/agents/factory.md`, `plugins/sdlc/agents/live.md`, `plugins/sdlc/agents/hybrid.md`
- Shared: `changelog.d/**`, `plugins/sdlc/adapters/**`

## Outcome

2027-01-02 · lane: full L2 · verdict: closed by reason (T-1756: Factory corrects tiny things at once, and all three modes answer questions without edits and ask before publishing. Commit 2d10042105b77dd276aaf4065479624d6f31ac7d is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
