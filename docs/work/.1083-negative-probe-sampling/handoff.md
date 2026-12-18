---
id: T-1083
issue: 234
title: "Measure negative-probe false fires with repeated samples"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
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

## Outcome
Run 2026-12-18, clean arm, `context_review.py probe --only-set negative --samples 3 --budget 5`, on main at 58b9a9f41 (records: `.sdlc/runtime/tasks/context-review-2026-12-18-neg3/`, git-ignored). 90 probes, 2.05 USD.

| Probe | False fires of 3 | Skill |
|---|---|---|
| neg.01 to neg.03 | 0, 0, 0 | |
| neg.04 | 3 | `sdlc:checks-that-bite` (3 of 3) |
| neg.05 to neg.30 | 0 each (26 probes) | |
| Total | 3 of 90 | mean 1.0 per 30 |

- outcome metric: negative false fires per 30 (mean of 3 samples): 1.0, all on one probe (before: 1 to 2 in single samples, a different skill each time). neg.17 fired 0 of 3, so its earlier fires were noise.
- Host skills (not marketplace false fires): neg.17 to `run` 3 of 3, neg.19 to `workflow-authoring` 3 of 3, neg.24 to `run` 2 of 3, neg.26 and neg.27 to `run` 1 of 3.
- Changed: `sdlc:checks-that-bite` (fired on neg.04 "Add a unit test for the parse_date function" in 3 of 3) gets the NOT clause "adding an ordinary unit test (write it directly)". Recheck (`-neg3-recheck2`): neg.04 1 of 3, its two positive probes 6 of 6. sdlc listing 4,969 characters, within its 5,000 budget; the other plugins are unchanged.
- Harness: `probe --samples N` (ids `<id>#s1..#sN`, `base_id` on each record), `score` reports `false_fire_rate` per base probe, and `--budget` now reserves the largest probe cost seen for each running probe so a parallel run stays under it. Total spend for this ticket 2.36 USD of the 5 USD approved.

## Outcome

2026-12-18 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 58b9a9f4150a
- Changed: see commits
- Commits: 75d8441 T-1083: probe --samples, per-probe false-fire rate, checks-that-bite NOT clause; 073460e T-1083: record lane T-1083-t1083
- Check: 1 `python3 scripts/context_review.py selftest` exits 0 and covers the sample count with a negative ...: pass
- Check: 2 The Outcome lists each negative probe's false-fire count out of 3 and the total: pass
- Check: 3 `python3 scripts/check-packaging.py` prints `PASS`, and every plugin's listing stays within its w...: pass
- Check: 4 Outcome metric: negative false fires per 30 (mean of 3 samples), before 1 to 2 in single samples: pass
- Follow-up: note: scripts/context_review.py probe --budget is now stricter, since... -> notes.md
- Follow-up: note: I did not re-run live claude -p probes cost -> notes.md
