---
id: T-1562
issue: 1127
title: "repository: a joined batch takes a later pull request also after a commit of the maintainer"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
The maintainer adds a missing changelog entry to a joined batch and can still take in one more pull request.

## Intent
- Do: Change the check of the trial's head in `scripts/join-prs.py --add`.
- Non-goals: Writing changelog entries by itself; a change to `--continue`; taking a head out of a batch again.
- Done when: the criteria below hold.

## Context
Seen on 2026-12-30 with the batch of twelve pull requests: two of them had no changelog entry, so the maintainer committed both to the trial. After that `--add` stopped with `unexpected trial HEAD`, and the commit had to be taken out and put back by hand. `extend()` compares the head with the saved tip exactly. This builds on #1113, which is on its way to main in batch 5: start from its head.

## Acceptance criteria
- [ ] 1. When the saved tip is an ancestor of the trial's head and the trial is clean, `--add` goes on from that head and names the commits that it found.
- [ ] 2. When the saved tip is no ancestor of the head, `--add` still refuses, names both commits and changes nothing.
- [ ] 3. After joining, the command names each pull request of the batch that brings no changelog entry. That is a note, not a failure.
- [ ] 4. Each new rule has a test that fails without it, and the maintainer guide says the first point in one sentence.

## Constraints
- Files: `scripts/join-prs.py`, `scripts/test_join_prs.py`
- Shared: `changelog.d/**`, `docs/references/maintainer-guide.md`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1562: A later pull request can join after a commit of the maintainer; read in full, its tests passed in the batch. Commit b4623b4346565294db9f2eab6dfbb1c8eb78c575 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
