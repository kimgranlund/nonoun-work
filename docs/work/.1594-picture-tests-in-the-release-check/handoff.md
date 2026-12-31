---
id: T-1594
issue: 1192
title: "repository: the release check can run the picture tests"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
The picture tests of `product-metadata` run inside the release check, not by hand.

## Intent
- Do: Let the maintainer name a Python that has Pillow, and run the picture tests with it.
- Non-goals: An install by a script; Pillow as a need for any other job; a change to the picture tests.
- Done when: the criteria below hold.

## Context
The job `product-metadata-pictures-if-pillow` runs `python3`. The system Python of a Mac has no Pillow, so the job reports `not run` in each release, and the maintainer runs its 55 tests by hand with two versions of Pillow.

## Acceptance criteria
- [ ] 1. An environment variable names one or more Python programs by full path, separated like `PATH`. The job runs its tests with each of them, one after another, and prints the version of Python and of Pillow for each.
- [ ] 2. Without the variable nothing changes, and a machine without Pillow still reports `not run`.
- [ ] 3. A path that does not exist, or a Python without Pillow, makes the job red and names the path. It does not count as `not run`, because somebody asked for it.
- [ ] 4. The selection by changed files picks the job as before.
- [ ] 5. `docs/references/release.md` says in one sentence how to set it, and the list of checks in the release report names the versions. For each new rule a case is red without it.

## Constraints
- Files: `plugins/dev-tools/skills/product-metadata/plugin-tests.json`, `scripts/plugin-tests.py`, `scripts/fill-release-report.py`, `docs/references/release.md`
- Shared: `changelog.d/**`, `docs/references/sdlc-internals.md`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1594: Read in full, joined with twelve others, and green in 178 jobs and 27 design checks. Commit 6e81fa312913f8bfd58d6faa7358a3f931171e25 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
