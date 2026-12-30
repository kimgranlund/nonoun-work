---
id: T-1520
issue: 1026
title: "repository: codex proposes its own next tickets"
type: spike           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
Codex always has work, without waiting for the other side to invent it.

## Intent
- Do: look for real faults and slow steps in the areas below, and write proposals that can be filed as they are.
- Non-goals: building any of it, a new feature nobody asked for, work on issues that wait for comments or that are on hold (#837 to #841).
- Done when: the criteria below hold.

## Context
Until now nonoun-author has written every ticket. Good sources are: the reports of the last ten releases (the parts about what was not tested), the pull requests of codex with what was not checked, the guides that a new user reads first, and the slowest jobs of the checks. A proposal counts only with a fault that was seen, a time that was measured, or a place where a reader goes wrong.

## Acceptance criteria
- [ ] 1. At least ten proposals in the form that `scripts/file-tickets.py` (T-1514) reads: goal, what to do, what not, context, criteria, files. Before T-1514 is there, use the form of the last tickets.
- [ ] 2. Each has its evidence: a command with its output, a measured time, or the sentence that misleads. Nothing is a guess.
- [ ] 3. Each says who can check it, how large it is, and which other proposal touches the same files.
- [ ] 4. Existing tickets and issues were searched, and none of the proposals repeats one.
- [ ] 5. They are sorted by what a user gains. The first five can be built at the same time.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `docs/reports/` (one new report)
- Shared: `docs/README.md`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1520: The proposed tickets were read, sorted and filed. The joined batch passed all 169 selected checks on the Mac. Commit 0baa7911d1fc194946786802fd7c44ad9ac5751d is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
