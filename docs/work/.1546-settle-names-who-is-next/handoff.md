---
id: T-1546
issue: 1092
title: "repository: a ticket that stays open after its pull request says who is next"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
After `scripts/settle-prs.py` no open ticket is left without a `next:` label.

## Intent
- Do: Let a row with `keep_open` name who is next, and set that label on the ticket in place of the old one.
- Non-goals: Another way to close tickets; a change to the verdict comment; labels on pull requests that are done.
- Done when: the criteria below hold.

## Context
On 2026-12-30 batch 2 was settled with two rows that keep their ticket open (#805 and #1017). The script removed `next:claude` from both and set nothing, so `scripts/coordination-look.py` reported each as `label fault (missing next:)`. The labels were repaired by hand.

## Acceptance criteria
- [ ] 1. A row with `keep_open` must say who is next, one of `claude`, `codex` and `kim`. A row without it is refused before anything is changed, and the message names the pull request.
- [ ] 2. A row without `keep_open` that names who is next is refused as well.
- [ ] 3. After `--go` the open ticket has exactly the one `next:` label that the row names. A case shows it with a fake `gh` and fails on the old script.
- [ ] 4. The preview prints the label that will be set.
- [ ] 5. A second run after a stop in the middle ends in the same state and sets nothing twice.
- [ ] 6. The usage text or the guide that describes the batch file names the new field.

## Constraints
- Files: `scripts/settle-prs.py`, `scripts/test_settle_prs.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1546: Read in full. In batch 4 the long check (173 jobs) and the design check (56 checks) passed on the joined commit. Commit ea249c8028d5c97a9397bca0290d8678c1a176f9 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
