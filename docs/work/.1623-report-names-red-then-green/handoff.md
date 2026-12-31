---
id: T-1623
issue: 1250
title: "repository: the release report names a check that was red before it was green"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A reader of a release report sees each repeat without a person having to remember it.

## Intent
- Do: Keep the first result when the local release check runs again on the same commit, and let `fill-release-report.py` write it into the report.
- Non-goals: A judgement whether a failure was harmless; a repair of the failing test; a change to what may be tagged.
- Done when: the criteria below hold.

## Context
The release guide says that a green repeat alone does not settle a failure. For 1.0.101 the test `run-selftest` was red and then green on the same commit. The rows of the report show only the green repeat, so the paragraph about it was written by hand. Please start after the ticket about running all three parts, because both change the same script.

## Acceptance criteria
- [ ] 1. After a red job and a green repeat on one commit, the record holds the name of the job, both results and both times.
- [ ] 2. `fill-release-report.py` writes one line for each such job into its own section, and nothing when there was none.
- [ ] 3. The line leaves a visible place for the cause and the ticket. The script refuses to finish the report while that place is empty.
- [ ] 4. A new commit starts a new record. A record from another commit is never shown.
- [ ] 5. Cases cover a repeat that is green, one that is red again, and two repeats.

## Constraints
- Files: `scripts/release-check-local.py`, `scripts/fill-release-report.py`, `scripts/test_fill_release*.py`
- Shared: `changelog.d/**`, `docs/references/release.md`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1623: Read in full and checked on a Mac together with #1261 and #1263. Every job of the long check passed. Commit cca6048ed605eb8a2ee8b2d78f24fe6d5a0d897b is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
