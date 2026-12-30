---
id: T-1493
issue: 984
title: "repository: one command answers and closes the pull requests of a merged batch"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
After a joined batch is on `main`, one command posts the verdicts, closes the tickets and closes the stacked pull requests.

## Intent
- Do: a script beside `scripts/join-prs.py` that does what the maintainer session wrote by hand for each of the last batches.
- Non-goals: a merge, a push, a tag, a decision about a verdict, a change of `messages.py` or `tickets.py`.
- Done when: the criteria below hold.

## Context
For 1.0.98 there were 29 pull requests. For each: check that its head is in `main`, find the newest review request, write the verdict with `messages.py form`, comment, remove `next:claude`, close the ticket with `tickets.py close --reason`. Then seven stacked pull requests stayed open on GitHub although their heads were in `main`, and were closed by hand. The input is a small JSON file: per pull request the head, the ticket, the sentence of the reviewer and, if so, why the ticket stays open.

## Acceptance criteria
- [ ] 1. Without `--go` it changes nothing and prints one line for each pull request: number, ticket, head in `main` or not, review request found or not, what it would do.
- [ ] 2. A pull request whose head is not in `main`, or whose head on GitHub differs from the head in the file, is left alone and named. The others go on. The exit code says that something was left.
- [ ] 3. A second run after a stop in the middle posts no comment twice and closes nothing twice.
- [ ] 4. A ticket marked as staying open gets its reason in the comment and is not closed.
- [ ] 5. A stacked pull request that GitHub keeps open is closed with a comment that names the commit in `main`.
- [ ] 6. All cases run with a stand-in for `gh`. No test reaches GitHub.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `scripts/settle-prs.py`, `scripts/test_settle_prs.py`, `plugins/sdlc/scripts/check.sh`, `docs/references/maintainer-guide.md`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1493: Read at this commit, no finding. The joined checks of all 20 changes passed: 168 jobs, the design gate and the browser checks of the changed skills. Commit 4f8858278e6abe38cf42dbb948328f7e98b329ae is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
