---
id: T-1647
issue: 1293
title: "repository: a command says which outside links in the skills no longer answer"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A reader of a skill does not land on a page that is gone.

## Intent
- Do: Write a read-only command that tries each outside link in the plugins once, and repair what it finds.
- Non-goals: A part of the gate or of a release; repairing links in old reports; following a link further than the page itself.
- Done when: the criteria below hold.

## Context
The Markdown files of the plugins name 540 different outside addresses. Nothing tests them: `docs_check.py` reads links inside the repository only.

## Acceptance criteria
- [ ] 1. The command groups the result: answers, moved for good with the new address, gone, refused to an automatic reader, no answer. A refusal is never called gone.
- [ ] 2. It asks each site slowly, one request at a time per site, with a limit in time, and sends nothing but the request.
- [ ] 3. Each link that is gone is replaced by a page that carries the same claim, or the claim is marked as without a source. The pull request lists every one.
- [ ] 4. Example addresses such as `example.com` are left out by a rule that is stated.
- [ ] 5. The tests use a local server and no network.

## Constraints
- Files: `scripts/outside-links.py`, `scripts/test_outside_links.py`, `plugins/*/skills/**/*.md`
- Shared: `changelog.d/**`, `plugins/*/changelog.d/**`

## Outcome

2027-01-01 · lane: full L2 · verdict: closed by reason (T-1647: Read in full and run once for real: 436 links, none gone, 25 moved for good, 56 refuse an automatic reader. Commit 4ecbcb494bdb537cea5926d98b548b70dbe00962 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
