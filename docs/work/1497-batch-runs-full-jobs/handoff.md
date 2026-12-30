---
id: T-1497
issue: 994
title: "repository: a joined batch runs the full checks of what it changed before it reaches main"
type: feature        # feature | bug | chore | spike | idea
status: ready     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
---

## Goal
A fault that only the full check sees is found while the pull requests are joined, not in the release check.

## Intent
- Do: the guide for a joined batch and the last lines of `scripts/join-prs.py` name the right commands, and the commands do what they say.
- Non-goals: the full check of files that nobody changed, a change of the landing gate of a single ticket.
- Done when: the criteria below hold.

## Context
The batch of 1.0.98 went to `main` after `check.sh --fast --changed main` and `check-design.sh --changed main`. Two parts of the ticket tests that run only without `--fast` were red in the release check after 42 minutes. `check.sh --changed main` without `--fast` chooses such jobs too. The browser checks of changed skills run only with `DESIGN_PLAYWRIGHT` set.

## Acceptance criteria
- [ ] 1. After a join `scripts/join-prs.py` prints the exact commands for the check of the batch: the full jobs of the changed files, the design gate and the browser checks of the changed skills. A test compares the printed commands with the options the scripts take.
- [ ] 2. A case shows that a change of `plugins/sdlc/scripts/tickets.py` chooses the parts of `ticket_issues` with the printed command, and that `--fast` leaves them out.
- [ ] 3. The maintainer guide names the same commands in one place, says how they differ from the gate of a single ticket, and has no second list.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `scripts/join-prs.py`, `scripts/test_join_prs.py`, `docs/references/maintainer-guide.md`
- Shared: `changelog.d/**`
