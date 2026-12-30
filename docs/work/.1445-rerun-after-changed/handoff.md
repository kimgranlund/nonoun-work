---
id: T-1445
issue: 888
title: "sdlc: a red partial check repeats only what failed"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
After a red `check.sh --changed`, one command runs only the failed jobs again and those that the repair touches.

## Intent
- Do: `check.sh --changed` keeps a record of its own, and `--rerun` can continue it.
- Non-goals: a change to what `--changed` picks; use of such a record as proof for a release.
- Done when: the criteria below hold.

## Context
`check.sh` and `check.sh --fast` write a run record, and `--rerun` reads it. `--changed` writes none. On 29 December a joint check of nine pull requests ran 161 jobs in 2,624 s. Two were red because three generated files were out of date. `--rerun` then said "refused: no run record", and the next run took 135 jobs and 989 s to prove a repair that touches a few of them.

## Acceptance criteria
- [ ] 1. After a red `--changed` run, a rerun runs the failed jobs and the jobs that a change since then picks, and no other. A case counts them.
- [ ] 2. The result says that it completes a `--changed` run, with its base and the number of jobs taken over. It never reads as a full or a fast run.
- [ ] 3. A `--changed` run never overwrites or completes the record of a full or fast run. A release cannot be proven with it. A case for each, red without its rule.
- [ ] 4. When the base has moved on, or HEAD no longer contains the recorded commit, the rerun refuses and names the command to use.
- [ ] 5. Jobs that `--changed` would pick today and that the record does not hold are run.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/check.sh`, `plugins/sdlc/scripts/check_select.py`
- Shared: `changelog.d/**`, `plugins/sdlc/AGENTS.md`

## Outcome

2026-12-29 · lane: full L2 · verdict: closed by reason (Built by codex in PR #891, checked by nonoun-author at f363767de, merged with 8f6bb7cf8. I repeated the case that failed: a red full record stays untouched by a partial run, and a plain --rerun then runs just its red job.) · verifier: none · base: none
- Changed: see commits
- Commits: none
