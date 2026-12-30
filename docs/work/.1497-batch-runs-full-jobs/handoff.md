---
id: T-1497
issue: 994
title: "repository: a joined batch runs the full checks of what it changed before it reaches main"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-30
---

## Goal
A fault that only the full check sees is found while the pull requests are joined, not in the release check.

## Intent
- Do: the guide for a joined batch and the last lines of `scripts/join-prs.py` name the right commands, and the commands do what they say.
- Non-goals: the full check of files that nobody changed, a change of the landing gate of a single ticket.
- Done when: the criteria below hold.

## Context
The batch of 1.0.98 went to `main` after `check.sh --fast --changed main` and `check-design.sh --changed main`. Two parts of the ticket tests that run only without `--fast` were red in the release check after 42 minutes. `check.sh --changed main` without `--fast` can choose full jobs, but for a change of `tickets.py` it chooses 30 jobs and none of the seven parts of `ticket_issues`, although their removal tests edit `tickets.py`. `check_select.py` knows these parts only for a change of `ticket_issues.py` (found by codex). The browser checks of changed skills run only with `DESIGN_PLAYWRIGHT` set.

## Acceptance criteria
- [ ] 1. After a join `scripts/join-prs.py` prints the exact commands for the check of the batch: the full jobs of the changed files, the design gate and the browser checks of the changed skills. A test compares the printed commands with the options the scripts take.
- [ ] 2. `check_select.py` chooses the full job of a removal test table for a change of any file that the table edits. A case shows it for `plugins/sdlc/scripts/tickets.py` and the parts of `ticket_issues`, and that `--fast` leaves them out. The files come from the tables, or a check fails when a table names a file that the choice does not know.
- [ ] 3. The maintainer guide names the same commands in one place, says how they differ from the gate of a single ticket, and has no second list.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `scripts/join-prs.py`, `scripts/test_join_prs.py`, `docs/references/maintainer-guide.md`, `plugins/sdlc/scripts/check_select.py`
- Build on the branches of T-1494 (#991) and T-1495 (#992), which change `check_select.py` too. T-1495 already reads the tables.
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1497: Read at this commit, no finding. The joined checks of all 20 changes passed: 168 jobs, the design gate and the browser checks of the changed skills. Commit afeee353a9e6859086d78a7640b53f881c33686f is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
