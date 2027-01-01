---
id: T-1654
issue: 1300
title: "sdlc: a report says what works on Windows"
type: spike           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A person on Windows knows before the setup what works, and the maintainer knows what a repair would cost.

## Intent
- Do: Read and try the parts of the sdlc plugin that depend on the system, and write a report with one recommendation.
- Non-goals: Repairing anything; a promise of support; renting a machine.
- Done when: the criteria below hold.

## Context
The last three releases each name a part that was tried on macOS and Linux only. Nothing says whether Windows is supported. The code uses file locks, process groups, signals, `ps`, Bash and symbolic links.

## Acceptance criteria
- [ ] 1. A table by command: works, works in WSL, does not work, not known. Each row names the line or the try behind it.
- [ ] 2. What was only read and what was tried is marked. Without a Windows machine nothing is called tried.
- [ ] 3. The first thing that fails for a new user on Windows is named, with the words they would see.
- [ ] 4. Three ways to go on, each with its size: say that only WSL is supported, repair the setup and the daily commands, or repair everything. One is recommended.

## Constraints
- Files: `docs/reports/2027-01-sdlc-on-windows.md`
- Shared: `docs/README.md`

## Outcome

2027-01-01 · lane: full L2 · verdict: closed by reason (T-1654: Read in full. The recommendation goes to the maintainer as a question. Commit 289f37d0bce30182f859fce0d9e80b70070e03c9 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
