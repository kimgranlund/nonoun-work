---
id: T-1352
issue: 731
title: "checks: one script runs the local release check the way CI does"
type: feature        # feature | bug | chore | spike | idea
status: claimed        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1351]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-27
branch: lane/T-1352-t1352
worktree: .worktrees/T-1352-t1352
---

## Goal
What is green in the local release check is green in the release CI.

## Intent
- Do: one script that runs the checks of the release CI with its Node version and with a Python that writes `__pycache__` beside the scripts.
- Non-goals: a Linux machine or container; changing the CI; the browser suite.
- Done when: the criteria below hold.

## Context
From a review of this repository made with the skill `testing-review` on 2026-12-26, at commit `725f13125`. The maintainer chose this entry the same day. Numbers below are single measurements from that review.
Both failed release runs came from such a difference. 1.0.83: Node 22 in CI and Node 24 on the Mac wrote another last digit. 1.0.90: Apple's Python keeps `__pycache__` in another folder, and a test read the folder as a change. `docs/references/release.md`, step 10, describes both settings by hand.

## Acceptance criteria
- [ ] 1. The script reads the Node version from `.github/workflows/release-check.yml`. With another Node first on the path it stops with a message that says which one it needs and how to name its folder. It installs and downloads nothing.
- [ ] 2. It starts the full check and the design gate with a Python that writes `__pycache__` beside the scripts, and shows that this is so before it starts.
- [ ] 3. It runs the two one after the other, stops at the first red one, and prints one line for each with the number of jobs, the time and the commit.
- [ ] 4. A step in the workflow file that the script does not run is named as "only in CI".
- [ ] 5. Tests without the real checks show: wrong Node refused, right Node accepted, a missing version line refused, red passed on, the Python setting in effect.
- [ ] 6. `release.md` names the script in place of the description by hand.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `scripts/release-check-local.*`, `docs/references/release.md`
- Shared: `changelog.d/**`, `plugins/sdlc/scripts/check.sh`, `docs/references/sdlc-internals.md`
