---
id: T-1083
issue: 234
title: "Measure negative-probe false fires with repeated samples"
type: chore           # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-17
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1083-t1083
worktree: ../nonoun-work.worktrees/T-1083-t1083
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
Tell noise from a real regression in the negative probe set after the listing trim, by running each negative probe several times.

## Context
- Before the trim (2026-12-17, clean arm): 0 of 30 negatives loaded a marketplace skill.
- After wave D (2026-12-18, clean arm, one sample each): run 1 had 1 false fire (`neg.17` to `sdlc:agent`); after T-1082 fixed that description, run 2 had 2 (`neg.17` to `sdlc:checks-that-bite`, `neg.04` to `sdlc:scout`). A different skill fired each time. Records: `.sdlc/runtime/tasks/context-review-2026-12-18/` and `-neg/` (git-ignored, this machine).
- Each probe runs once from an empty scratch dir, so a request about code with no code present may pull the model toward a helper skill.
- Cost: about 0.05 USD a probe; 3 samples of 30 is about 4.50 USD. The maintainer approved filing this on 2026-12-18; ask before spending past 5 USD.

## Do
- Add a sample count to `scripts/context_review.py probe` (for example `--samples N`, ids suffixed per sample) and have `score` report the false-fire rate per probe.
- Run the negative set with 3 samples on main and record the per-probe rate in the ticket's Outcome.
- Change a description only for a skill that fires on the same probe in at least 2 of 3 samples, and only with a NOT clause that names that kind of request.

## Acceptance criteria
- `python3 scripts/context_review.py selftest` exits 0 and covers the sample count with a negative control.
- The Outcome lists each negative probe's false-fire count out of 3 and the total.
- `python3 scripts/check-packaging.py` prints `PASS`, and every plugin's listing stays within its wave D budget (`context_review.py inventory`).
- outcome metric: negative false fires per 30 (mean of 3 samples), before: 1 to 2 in single samples.
