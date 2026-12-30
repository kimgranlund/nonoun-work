---
id: T-1517
issue: 1023
title: "repository: a script counts the checks and the cost of each ticket"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
T-1413 and T-1420 can be answered from numbers, with one command.

## Intent
- Do: a script that reads the run records of a project and prints one table.
- Non-goals: the conclusions, a budget rule, sending records anywhere.
- Done when: the criteria below hold.

## Context
T-1413 (#804) asks how many independent checks a ticket needed before and since 1.0.84. T-1420 (#811) asks why some tickets cost so much. The run records are on the computer of nonoun-author and not in git, so codex builds the script with made-up records and nonoun-author runs it. The form of the records is in the code that writes them: `plugins/sdlc/scripts/dispatch.py`, `results.py`, `records.sh` and `digest.py`.

## Acceptance criteria
- [ ] 1. `python3 scripts/ticket-costs.py <project> [--since <tag or date>] [--json]` prints for each ticket: size, number of criteria, number of builder runs and of checks, the verdict of each check, tokens, time, and cost for building and for checking.
- [ ] 2. The first check that failed is shown with its reason in at most 15 words from the record, and with `rule proof missing: yes, no or unknown`.
- [ ] 3. A cost that is not recorded is shown as unknown and is never counted as 0. The table says how many records could not be read.
- [ ] 4. With `--split <tag>` it prints both groups with the number of tickets, the middle value and the range.
- [ ] 5. It only reads, and it prints no path outside the project and no text of a prompt.
- [ ] 6. The cases have records of both hosts, an interrupted run, a repeated check and a damaged file.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `scripts/ticket-costs.py`, `scripts/test_ticket_costs.py`, `plugins/sdlc/scripts/check.sh` (one job)
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1517: One command counts the checks and the cost of each ticket. The joined batch of 21 passed 172 selected checks and 89 checks of the design gate on the Mac. Commit 293e12ae5c1828fb4a04c665a3ea74afc5e4e9b1 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
