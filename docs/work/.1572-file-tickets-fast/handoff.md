---
id: T-1572
issue: 1142
title: "repository: filing three tickets takes less than half a minute"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A new batch of tickets does not hold up main.

## Intent
- Do: Speed up `scripts/file-tickets.py --go`.
- Non-goals: Fewer checks before filing; a preview that says less.
- Done when: the criteria below hold.

## Context
On 2026-12-30 three tickets took about two minutes to file on a busy machine with 20 cores. The preview makes a repository of its own and runs the document and ticket checks there.

## Acceptance criteria
- [ ] 1. A profile first: where the time goes, in seconds for the preview, GitHub, Git and each check.
- [ ] 2. With a stand-in for `gh` that answers after half a second, filing three tickets takes at most a third of the time it takes today, measured before and after on the same machine.
- [ ] 3. Each fault that the preview refuses today is still refused, shown by the existing cases.
- [ ] 4. A run that breaks off after the first ticket can be started again and files no ticket twice.

## Constraints
- Files: `scripts/file-tickets.py`, `scripts/test_file_tickets.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1572: Filing reads the history faster; read in full, its tests passed in the batch. Commit 717ee53db4442c4ad92194b283b93c536dd0b108 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
