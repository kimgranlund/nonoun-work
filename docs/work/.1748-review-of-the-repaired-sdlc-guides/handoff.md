---
id: T-1748
issue: 1501
title: "review: the repaired guides of sdlc agree with each other and with the programs"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-02
---

## Goal
The next release does not tell a reader two different things.

## Intent
- Do: Read, in a fresh session that built none of it, every guide of sdlc that changed between `v1.0.102` and main. Compare the guides with each other, with the roles in `plugins/sdlc/agents/` and with what the commands print.
- Non-goals: Repairing what you find (each finding becomes its own ticket); matters of taste; guides that did not change.
- Done when: the criteria below hold.

## Context
About twenty pull requests changed the guides of sdlc one by one, each with its own trial. Nobody has read the result as a whole. Likely faults: one guide uses a path or a name that another one gave up, two guides send the same question to different places, an example that no longer runs. Start when a comment in #824 says that the joined batch is in main.

## Acceptance criteria
- [ ] 1. The report names every guide that was read, and the commit.
- [ ] 2. Each finding has file and line on both sides, what a reader would do wrong, and how sure it is.
- [ ] 3. Every command of these guides that needs no account ran once, and the report lists those that did not run with the reason.
- [ ] 4. Findings that should stop the release stand first. If there are none, the report says so.

## Constraints
- Files: `docs/reports/**`
- Shared: none

## Outcome

2027-01-02 · lane: full L2 · verdict: closed by reason (T-1748: The review of 54 guides is recorded. Its findings became T-1763 (#1537) and T-1764 (#1538). Commit c585acb7a5f99b1bc37964fe2d319c8f4bdd215a is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
