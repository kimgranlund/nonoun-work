---
id: T-1591
issue: 1180
title: "sdlc: the full check says when a job did not run instead of calling it ok"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A reader of the result list can tell a job that passed from a job that ended green because a tool was missing.

## Intent
- Do: Give the pool of `plugins/sdlc/scripts/check.sh` a third word, `not run`, for a job that ends with 0 and says so itself.
- Non-goals: Turning such a job red, changing what a job tests, a new requirement for contributors.
- Done when: the criteria below hold.

## Context
The job `product-metadata-pictures-if-pillow` ends with 0 where Python has no Pillow. It prints a line that starts with `NOT RUN:`, but the list still says `ok: product-metadata-pictures-if-pillow (0s)`. A release check could then look complete without the picture tests.

## Acceptance criteria
- [ ] 1. First say in the PR which sign you chose for a job to report this, and why an ordinary job cannot give it by accident. A line that merely quotes the words in the middle of other output does not count.
- [ ] 2. With Pillow missing the list shows the job as not run, with its reason. With Pillow present it shows ok.
- [ ] 3. A job that fails stays red, also when it printed the sign.
- [ ] 4. The run record keeps the state, and its readers (`--rerun`, the fill of the release report) are looked at: the PR names each reader and what it now does. A not run job is never counted as passed, and it does not stop a release by itself.
- [ ] 5. Each rule has a case that is red without it.

## Constraints
- Files: `plugins/sdlc/scripts/check.sh`, `plugins/sdlc/scripts/check_pool.py`, `plugins/sdlc/scripts/check_select.py`, `scripts/release-check-local.py`, `scripts/fill-release-report.py`, `scripts/test_*.py`
- Shared: `changelog.d/**`, `docs/references/sdlc-internals.md`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1591: The full check on a real Mac named the picture tests as the only job that did not run, among 177 jobs. Commit a21e0e88db44fbba3e7c37e6bfd1b5a708f57ba3 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
