---
id: T-1571
issue: 1141
title: "repository: the verdicts of a batch are sent in two minutes and take a pull request without a ticket in its title"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
Main is free again soon after a batch lands.

## Intent
- Do: Speed up `scripts/settle-prs.py --go`, and let a row name the ticket of a pull request whose title has none.
- Non-goals: A weaker check of the head, the review request or the ticket; more than one writer in `docs/work/`.
- Done when: the criteria below hold.

## Context
On 2026-12-30 the twelve verdicts of batch 5 took about eight minutes, some 40 seconds each, while a single `gh` call takes half a second. Nothing else may be committed to main in that time, so the next landing waits. Two of the twelve were refused with `ticket does not match PR title`: #1085 and #1118 came from outside the Codex round, and their titles carry no ticket number. The maintainer closed both by hand.

## Acceptance criteria
- [ ] 1. A profile first: where the time of one row goes, in seconds for GitHub, Git and closing the ticket.
- [ ] 2. With a stand-in for `gh` that answers after half a second, twelve rows finish in at most a quarter of the time they take today, measured before and after on the same machine. Comments, labels and closed tickets are the same as before.
- [ ] 3. A title without any ticket number is accepted when the row names the ticket and that ticket is open. A title with another ticket number is still refused.
- [ ] 4. A run that breaks off in the middle can be started again. No comment is posted twice, and every ticket is closed once.
- [ ] 5. For each new rule a case is red without it.

## Constraints
- Files: `scripts/settle-prs.py`, `scripts/test_settle_prs.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1571: Verdicts are sent faster and a title without a ticket number is accepted; read in full, its tests passed in the batch. Commit b5907221c1d7621e9ca9b16718663085bbe5d4aa is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
