---
id: T-0991
title: "dispatch.py record fills duration_ms when the caller passes none"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0991-t0991
worktree: ../nonoun-work.worktrees/T-0991-t0991
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Every recorded solo and verifier run has a `duration_ms` in its `runs.jsonl` row, even when `dispatch.py record` gets no `--duration-ms`. This serves goal G-004 (`docs/goals/004-run-wall-time-recorded.md`), measured by K-006 (`docs/kpi/006-runs-without-duration.md`): 267 of 309 rows since 2026-11-10 have none.

## Intent
- Do:
  - Reproduce first: prepare and record a solo and a verifier in a throwaway repo without `--duration-ms`; the `runs.jsonl` row reads `duration_ms: null`.
  - When `--duration-ms` is absent, `record` derives it: from the attempt's `started_at` to the record time when an attempt file exists, else from the dispatch record's prepare time (a solo dispatch has no attempt file, T-0350), else from the first and last timestamps of `--transcript` when given. An explicit `--duration-ms` still wins.
  - Mark a derived value so a reader can tell it from a reported one (for example `duration_source: derived`), and say in `## Reading it` of K-006 that derived wall time includes queue and idle time.
  - Add a selftest case: a record with no `--duration-ms` writes a positive `duration_ms`. It must fail on the current code.
- Non-goals: no backfill of old rows; no change to `run.sh` (it already writes `duration_ms` from the host); no change to budgets beyond what reading the field already does.
- Done when: the criteria pass.

## Context
- `plugins/sdlc/scripts/dispatch.py` `record` (about line 1924) and its `--duration-ms` option (about line 2734); `started_at` and `finished_at` readers near lines 1036 and 1096. Rules and checks: `plugins/sdlc/AGENTS.md`.

## Acceptance criteria
- `python3 plugins/sdlc/scripts/dispatch.py selftest` exits 0, and the new case fails with the fix reverted (show the red run).
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0; `git diff --check` is clean.

## Constraints
- The failing test lands with the fix. No em dashes. No changelog, no version bump.

## Outcome

2026-12-10 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 06426ae1f1bb
- Changed: see commits
- Commits: b60678d T-0991: record derives duration_ms; b580442 T-0991: record lane T-0991-t0991
- Check: 1 `python3 plugins/sdlc/scripts/dispatch.py selftest` exits 0, and the new case fails with the fix ...: pass
- Check: 2 `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0; `git diff --check` clean: pass
- Follow-up: note: plugins/sdlc/scripts/solo_run.py:405 also derives duration for solo... -> notes.md
