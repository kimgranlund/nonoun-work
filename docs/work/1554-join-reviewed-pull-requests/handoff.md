---
id: T-1554
issue: 1110
title: "repository: one command joins the reviewed pull requests of a batch"
type: feature        # feature | bug | chore | spike | idea
status: ready     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
The maintainer joins a batch with one command, and the list for the verdicts is written from the same data.

## Intent
- Do: Add `scripts/join-prs.py`. It takes a list of pull requests with the commit that was read, joins them in order in a given workspace, runs the quick checks, and writes a draft for `settle-prs.py`.
- Non-goals: A push, a merge into main, a verdict, a comment or a label. Solving a conflict. The long check.
- Done when: the criteria below hold.

## Context
Four batches were joined by hand on 2026-12-30: fetch each head, compare it with the commit that was read, `git merge --no-ff -m "Join #n (T-...)"`, merge main, look for loosened checks with `loosened.py signs`, run `docs_check.py`, `check_spelling.py` and `check-packaging.py`, then write the same numbers and commits a second time for `settle-prs.py`. A copied number or commit can be wrong there. `scripts/settle-prs.py` holds the shape of its input and its own checks.

## Acceptance criteria
- [ ] 1. The input is a JSON list with pull request, ticket and full commit. Without `--go` the command prints the plan and changes nothing. One case.
- [ ] 2. It refuses, before the first join, a head that differs from the commit that was read, a ticket that does not belong to the pull request, a workspace with changes, and the checkout of `main`. One case for each.
- [ ] 3. A conflict stops it: the failed join is undone, the earlier ones stay, and the output names the pull request and the files. Started again it goes on after the ones that are in.
- [ ] 4. After the joins it merges `main` and runs the four quick checks named above. It prints one line for each, and its exit status is not 0 when one is red or a loosened check is found.
- [ ] 5. The draft for `settle-prs.py` has every pull request with its commit and ticket, but no verdict sentence, and `settle-prs.py` refuses it until a person or agent has written them. A case gives the finished draft to its preview.
- [ ] 6. The tests use Git repositories of their own and a stand-in for `gh`. The guide for the coordination names the command in one sentence.

## Constraints
- Files: `scripts/join-prs.py`, `scripts/test_join_prs.py`, `scripts/settle-prs.py`, `docs/references/maintainer-guide.md`
- Shared: `changelog.d/**`
