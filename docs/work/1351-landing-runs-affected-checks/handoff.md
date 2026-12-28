---
id: T-1351
issue: 730
title: "checks: a landing runs only the jobs its change can affect"
type: feature        # feature | bug | chore | spike | idea
status: claimed        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1350]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-27
branch: lane/T-1351-t1351
worktree: ../nonoun-work.wt/T-1351-t1351
---

## Goal
A landing waits only for checks that its change can turn red.

## Intent
- Do: use the changed tier for the landing gate of this repository, after proving that the selection covers every kind of file.
- Non-goals: changing the full check before a release or the release CI; other repositories' gates; faster tests.
- Done when: the criteria below hold.

## Context
From a review of this repository made with the skill `testing-review` on 2026-12-26, at commit `725f13125`. The maintainer chose this entry the same day. Numbers below are single measurements from that review.
101 of 187 merges since 2026-12-19 touch no file of `plugins/sdlc`, and each started 76 fast jobs. The setting is the line `land_gate:` in the root `AGENTS.md`. The selection is `plugins/sdlc/scripts/check_select.py`. This loosens the landing check, so a person approves the landing. The ticket before this one closed the gaps for catalogs, manifests and the tests of five plugins; without it a landing would test less than it seems.

## Acceptance criteria
- [ ] 1. A table in the report lists every kind of tracked file (by folder and ending), the jobs the selection starts for it, and for "nothing" the reason why no job can see it. No kind is missing.
- [ ] 2. A file that the selection does not know starts the whole fast tier, and so does an error while selecting. Tests show both.
- [ ] 3. Replay: for the last 50 landings on main the jobs that would have run are listed beside the jobs that did, with the job time saved. The method stands in the report.
- [ ] 4. For each group of files, one planted mistake is red with the new gate. For a change in `docs/` and one in a design skill only the fitting jobs run, and the report gives the waiting time.
- [ ] 5. The gate compares with the main that the lane is merged into, so a change that came in from main is not taken for the lane's own, and a mistake that shows only in both together is still red when one of the two files selects its job.
- [ ] 6. The text that describes the landing gate says what is left to the release: jobs that the selection did not start. The release steps still run everything.

## Constraints
- When a kind of file cannot be proven, it starts the whole fast tier.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `AGENTS.md`, `plugins/sdlc/scripts/check_select.py`, `plugins/sdlc/scripts/check.sh`, `docs/references/maintainer-guide.md`, `docs/references/release.md`
- Shared: `changelog.d/**`, `docs/references/sdlc-internals.md`
