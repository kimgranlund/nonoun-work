---
id: T-1749
issue: 1502
title: "review: the repaired guides of design and brand-design agree with each other"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-02
---

## Goal
A reader who uses two guides on one project gets one answer.

## Intent
- Do: Read, in a fresh session that built none of it, every guide of design and brand-design that changed between `v1.0.102` and main. Look at the borders: which guide owns colour, length, wording, icons, the brand idea and the released files.
- Non-goals: Repairing what you find (each finding becomes its own ticket); a judgment of the style; guides that did not change.
- Done when: the criteria below hold.

## Context
The linked spacing (#1448, #1472, #1473), the icons (#1469, #1470), the brand foundation (#1465 to #1468) and about twenty trials were built side by side. Their borders have been read only one pull request at a time. Start when a comment in #824 says that the joined batch is in main.

## Acceptance criteria
- [ ] 1. The report names every guide that was read, and the commit.
- [ ] 2. For each of the six questions above it names the one owner, or the two places that both claim it, with file and line.
- [ ] 3. Each example file and each command without an account ran once, and the report lists the others with the reason.
- [ ] 4. Findings that should stop the release stand first. If there are none, the report says so.

## Constraints
- Files: `docs/reports/**`
- Shared: none

## Outcome

2027-01-02 · lane: full L2 · verdict: closed by reason (T-1749: The review of the design and brand guides is recorded. I reproduced both wireframe faults. They are T-1765 (#1541), the two contract findings are T-1766 (#1542), and sharing a corpus is T-1767 (#1543). Commit d17d3780d9be76ad2393fc88228a6dd17c4c7a31 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
