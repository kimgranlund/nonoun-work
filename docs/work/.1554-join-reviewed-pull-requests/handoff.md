---
id: T-1554
issue: 1110
title: "repository: a joined batch takes a later pull request and writes the list for its verdicts"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A joined batch can still take a pull request that was read later, and the list for its verdicts is written from the same data.

## Intent
- Do: Let `scripts/join-prs.py` add heads to an existing trial, and write a draft for `settle-prs.py`.
- Non-goals: A second command for joining. A push, a verdict, a comment or a label. The long check.
- Done when: the criteria below hold.

## Context
`scripts/join-prs.py` (T-1510) joins heads into a new trial, checks them and runs the quick checks. Two steps are still done by hand. On 2026-12-30 one more pull request (#1100) was joined by hand into a batch that already stood, because `--continue` takes no new heads. And for each batch the same numbers and full commits were written again for `settle-prs.py`, together with the ticket numbers. A copied number or commit can be wrong there.

## Acceptance criteria
- [ ] 1. An option adds reviewed heads to an existing trial after the ones that are in, with the same checks of number and commit as for a new trial. It refuses a trial with changes, with an unfinished join, or with a head that was joined already. One case for each.
- [ ] 2. When local `main` has moved since the trial began, the same option brings it in first, and the output says so. One case.
- [ ] 3. After every successful run a draft for `settle-prs.py` lies outside the tracked files, and the command prints its path. It holds each joined pull request with its full commit and its ticket, read from the pull request. A pull request without exactly one ticket is named, and its place stays empty.
- [ ] 4. The draft holds no verdict and no sentence, and `settle-prs.py` refuses it until both are written. A case completes a draft and gives it to the preview of `settle-prs.py`.
- [ ] 5. The quick checks include `scripts/check_spelling.py`. The present cases pass unchanged.
- [ ] 6. The section on joining in the maintainer guide names both additions.

## Constraints
- Files: `scripts/join-prs.py`, `scripts/test_join_prs.py`, `scripts/test_settle_prs.py`, `docs/references/maintainer-guide.md`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1554: Read in full and used for batch 5 itself. Adding a later pull request and the draft of verdicts both worked. The case after a commit of mine is #1127. Commit a34a3cf0276a492bde1d2b798c4f2641071636ad is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
