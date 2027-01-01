---
id: T-1646
issue: 1292
title: "repository: finishing a release leaves nothing to do by hand"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
After the last release command the report on main is complete.

## Intent
- Do: Let `finish-release.py` wait for the checks of the tag when asked, and bring the last two rows of the report to main.
- Non-goals: A release without the instruction of the maintainer; a change to the order of the steps before the tag.
- Done when: the criteria below hold.

## Context
First real use on 31 December for 1.0.102: all steps worked. Two things stayed by hand. The command ended at the step `ci` and had to be started again about 14 minutes later. And the step `read-back` filled the last two rows in the release folder only, so they had to be copied to main, committed and pushed.

## Acceptance criteria
- [ ] 1. `--wait` waits for the run of the tag and then goes on. Without it the command ends as today and names the command to go on.
- [ ] 2. A red run stops before the worksheet and `stable`, with the link of the run.
- [ ] 3. The last two rows are on main and on `wip/main` at the end. When main moved in between, only the report changes and nothing of others is lost. One case each.
- [ ] 4. A second run after the end changes nothing.
- [ ] 5. `docs/references/release.md` describes the new end.

## Constraints
- Files: `scripts/finish-release.py`, `scripts/test_finish_release.py`, `docs/references/release.md`
- Shared: `changelog.d/**`

## Outcome

2027-01-01 · lane: full L2 · verdict: closed by reason (T-1646: Read in full and checked on the Mac. The first real use is the next release. Commit 880ec84be7df5345862edd40f9130f17d826c04b is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
