---
id: T-0979
title: "dispatch.py wait and the agent-name lookup treat a closed ticket attempt as T-0796 status does"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0979-t0979
worktree: ../nonoun-work.worktrees/T-0979-t0979
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
dispatch.py wait and the agent-name lookup treat a closed ticket attempt as T-0796 status does.

## Intent
- Do:
  - First confirm the note below still holds on current main; if it does not, report `already-fixed` with the command that showed it.
  - `wait` and the agent-name state lookup use the same closed-ticket rule `status` got in T-0796, so a running attempt on a closed ticket does not read as running.
- Non-goals: no other behaviour change; no changelog; no version bump.
- Done when: the criteria pass.

## Context
- From `docs/work/NOTES.md` under T-0796, filed by the maintainer on 2026-12-10. The note, verbatim (paths updated from `plugins/sdlc-lite/`; line numbers may have drifted):
  > plugins/sdlc/scripts/dispatch.py:1099 and :1167: `wait` and the agent-name state lookup still use `attempt_state`, so a closed-ticket running attempt reads running there. note: outside the ticket's stated scope (`status`, `recover`, over-budget lines).
- Related closed ticket: T-0796. Read its Outcome before changing the code it touched. Plugin rules and checks: the owning plugin's `AGENTS.md`.

## Acceptance criteria
- The selftest of each changed script (`python3 plugins/sdlc/scripts/dispatch.py selftest`, or another script the fix lands in) passes, and the new case fails on the unchanged code (show the run). For `fanout.py` and `dispatch.py`, whose full selftest can exceed 10 minutes, the `check.sh --changed` shard jobs that run it count.
- `bash plugins/sdlc/scripts/check.sh --changed` passes; `git diff --check` is clean.

## Constraints
- The failing test lands with the fix. No em dashes.

## Outcome

2026-12-10 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 106514a47137
- Changed: see commits
- Commits: 695d38a T-0979: wait and the agent-name lookup treat a closed ticket attempt as status does; 9df939c T-0979: record lane T-0979-t0979
- Check: 1 Selftest of changed script passes and the new case fails on unchanged code: pass
- Check: 2 `bash plugins/sdlc/scripts/check.sh --changed` passes; `git diff --check` clean: pass
- Follow-up: note: a first check.sh --changed run with only SDLC_BASE_SHA exported and... -> notes.md
