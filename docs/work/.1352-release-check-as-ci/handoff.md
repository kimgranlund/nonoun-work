---
id: T-1352
issue: 731
title: "checks: one script runs the local release check the way CI does"
type: feature        # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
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

## Outcome

2026-12-28 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L2 (sonnet) · base: 7aa7562b2fbd
- Changed: see commits
- Commits: e6a34cf T-1352: check.sh names the new job in its header; e43d773 T-1352: one script runs the release checks as release CI does; 45b92ff T-1352: record lane T-1352-t1352
- Check: 1 The script reads the Node version from the workflow, stops on another Node with the version and h...: pass
- Check: 2 It starts both checks with a Python that writes `__pycache__` beside the scripts and shows this f...: pass
- Check: 3 One after the other, stop at the first red, one line each with jobs, time and commit: pass
- Check: 4 A workflow step the script does not run is named "only in CI": pass
- Check: 5 Tests without the real checks show wrong Node refused, right Node accepted, missing version line ...: pass
- Check: 6 `release.md` names the script in place of the description by hand: pass
- Deviation: loosened check approved: kim: "Yes, and for the others too" (27 Dec): the same yes counts for every ticket up to 1.0.96 that is finished and only needs its check. The only loosened line is that time budget approval, 67 of 60 minutes.: `docs/work/1352-release-check-as-ci/skips.md`: the ticket's 60m time budget no longer stops it at 67m (a `time budget approved` line raises the ceiling)
- Follow-up: decide: scripts/release-check-local.py has not run with the real full check... -> notes.md
- Follow-up: note: scripts/release-check-local.py:114 errors='replace' has no case... -> notes.md
- Follow-up: note: repo-wide check.sh was not run here no criterion names it -> notes.md
