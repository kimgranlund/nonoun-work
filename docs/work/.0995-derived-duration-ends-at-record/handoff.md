---
id: T-0995
title: "derived run duration ends at the role's last transcript line, not at record time"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-11
claimed_by: nonoun-author 2026-12-11
branch: lane/T-0995-t0995
worktree: ../nonoun-work.worktrees/T-0995-t0995
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
`cost_estimate.derived_duration_ms` measures a run from its start to the moment the role last wrote to its transcript, so a run recorded late does not count the conductor's wait as agent time.

## Context
- T-0991 added `derived_duration_ms(began, transcript)` in `plugins/sdlc/scripts/cost_estimate.py` (line ~157). It returns `now - began` whenever that is positive and uses the transcript only as a fallback.
- Observed 2026-12-11: the T-0992 and T-0993 solos were dispatched at 16:37:45Z and reported at 16:47Z and 16:48Z, but were recorded at 19:12Z. Both rows in `.sdlc/runtime/tasks/{0992-issue-sweep,0993-daily-report}/runs.jsonl` read `duration_ms` about 9279000 (154 minutes), and `dispatch.py prepare verifier` refused both with `time budget: ... used 154m of agent time, past its 60m`. The user approved past the gate.
- Callers: `dispatch.py` (~line 2030, `attempt['started_at']`) and `solo_run.py` (~line 406, the solo row's `ts`).
- `transcript_activity(path)` already reads the transcript's line timestamps.

## Acceptance criteria
- With a readable transcript, the derived duration is the transcript's last line timestamp minus `began` (falling back to the transcript's own span when `began` is unreadable). It uses `now` only when no transcript timestamp exists.
- A selftest case (in `cost_estimate.py` or the selftest that covers T-0991) builds a transcript whose last line is 10 minutes after `began`, while `now` is hours later, and asserts about 600000 ms. A copy with the old `now - began` order fails that case (an observed red run).
- `sdlc-internals.md` (the T-0991 paragraph) and K-006 `## Reading it` say the derived figure ends at the role's last transcript line.
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.

## Constraints
- Do not rewrite existing runs.jsonl rows.
- Keep the `duration_source: derived` key as it is.

## Outcome

2026-12-11 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: f8c0a7c2e987
- Changed: see commits
- Commits: a1de495 T-0995: derived run duration ends at the role's last transcript line; 0af9231 T-0995: record lane T-0995-t0995
- Check: 1 With a readable transcript, the derived duration is last line timestamp minus began, transcript s...: pass
- Check: 2 Selftest case asserting about 600000 ms, red on the old now - began order: pass
- Check: 3 sdlc-internals.md T-0991 paragraph and K-006 `## Reading it` say the figure ends at the last tran...: pass
- Check: 4 `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0: pass
- Follow-up: note: plugins/sdlc/scripts/cost_estimate.py:342 the in-file "negative... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/dispatch.py:1933 docstring line now exceeds... -> notes.md
