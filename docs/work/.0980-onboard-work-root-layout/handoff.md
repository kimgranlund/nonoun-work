---
id: T-0980
title: "onboard keeps docs_check green when it picks a ticket home in a repo with docs/layout.md"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0980-t0980
worktree: ../nonoun-work.worktrees/T-0980-t0980
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
onboard keeps docs_check green when it picks a ticket home in a repo with docs/layout.md.

## Intent
- Do:
  - First confirm the note below still holds on current main; if it does not, report `already-fixed` with the command that showed it.
  - In a repo with `docs/layout.md` (default `work/` home) and no `.sdlc/config`, onboard either keeps the declared `work/` home or adds `docs/tickets` to layout.md, so `docs_check.py` reports no D-1 or D-12 error after the first ticket. Reproduce in a scratch repo first.
- Non-goals: no other behaviour change; no changelog; no version bump.
- Done when: the criteria pass.

## Context
- From `docs/work/NOTES.md` under T-0857, filed by the maintainer on 2026-12-10. The note, verbatim (paths updated from `plugins/sdlc-lite/`; line numbers may have drifted):
  > plugins/sdlc/scripts/onboard.py (`ticket_root_change`): a repo that already has docs/layout.md with the default `work/` home but no `.sdlc/config` gets `work_root: docs/tickets`; observed in scratch repo r2, `docs_check.py` then reports `D-1 docs/tickets/` and `D-12 docs/tickets/ROADMAP.md` errors after the first ticket. The builder flagged this as an untested edge; no criterion covers it.
- Related closed ticket: T-0857. Read its Outcome before changing the code it touched. Plugin rules and checks: the owning plugin's `AGENTS.md`.

## Acceptance criteria
- The selftest of each changed script (`python3 plugins/sdlc/scripts/onboard.py selftest`, or another script the fix lands in) passes, and the new case fails on the unchanged code (show the run). For `fanout.py` and `dispatch.py`, whose full selftest can exceed 10 minutes, the `check.sh --changed` shard jobs that run it count.
- `bash plugins/sdlc/scripts/check.sh --changed` passes; `git diff --check` is clean.

## Constraints
- The failing test lands with the fix. No em dashes.

## Outcome

2026-12-10 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 4a7b44030e0b
- Changed: see commits
- Commits: 8ad22c6 T-0980: onboard keeps docs_check green with docs/layout.md; f82bbf9 T-0980: record lane T-0980-t0980
- Check: 1 onboard.py selftest passes and the new case fails on unchanged code: pass
- Check: 2 `bash plugins/sdlc/scripts/check.sh --changed` passes; `git diff --check` is clean: pass
