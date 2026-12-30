---
id: T-1527
issue: 1041
title: "sdlc: a conflict solved by hand passes the same checks as every landing"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
Nothing reaches `main` through a merge by hand that a normal landing would have stopped.

## Intent
- Do: check the result of a hand merge for conflict markers, for a weaker check, and with the protected checks of `main`, before `main` moves.
- Non-goals: a new way to approve; a change of how a conflict is reported.
- Done when: the criteria below hold.

## Context
Shown in a scratch repository by codex (#1030) and replayed by nonoun-author with the same result on 2026-12-30. The commands are in `docs/reports/2026-12-30-landing-gaps.md`. After a conflict the owner merges by hand in the integration tree and starts `finish` again. Then the landing step is skipped. A line `<<<<<<< left` came to `main`, a test lost one of its two assertions without a yes, and a protected check script became `echo ok` (rows 2260 and 2261).

## Acceptance criteria
- [ ] 1. A conflict marker in the hand merge stops the landing, with file and line. `main` does not move.
- [ ] 2. A hand merge that drops a case or an assertion that one side had needs the same approval as in a normal landing.
- [ ] 3. With `gate_files:` the protected checks of `main` run on the files of the hand merge, then the merged ones. Both must pass, or the known approval is needed.
- [ ] 4. A clean hand merge lands as before, in one more start of `finish`.
- [ ] 5. Each of the three rules has a case that is red without it, and a row in the table of removal tests.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/lane_landing.py`, `plugins/sdlc/scripts/lanes_tests/landing.py`
- Shared: `changelog.d/**`, `plugins/sdlc/references/worktrees.md`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1527: A conflict solved by hand now passes the same checks as every landing. The joined batch of 21 passed 172 selected checks and 89 checks of the design gate on the Mac. Commit 640b4d8177a9490add10731c3a824a8aa962d6f8 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
