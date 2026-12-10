---
id: T-0977
title: "tickets.py close strips only real file paths before matching follow-ups to tickets"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0977-t0977
worktree: ../nonoun-work.worktrees/T-0977-t0977
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
tickets.py close strips only real file paths before matching follow-ups to tickets.

## Intent
- Do:
  - First confirm the note below still holds on current main; if it does not, report `already-fixed` with the command that showed it.
  - Narrow the path-skip regex so a leading word such as `Node.js` is not taken for a path, and a follow-up keyed only by its short tail cannot match an unrelated ticket slug. Both cases in the selftest, each failing on the old regex.
- Non-goals: no other behaviour change; no changelog; no version bump.
- Done when: the criteria pass.

## Context
- From `docs/work/NOTES.md` under T-0675, filed by the maintainer on 2026-12-10. The note, verbatim (paths updated from `plugins/sdlc-lite/`; line numbers may have drifted):
  > plugins/sdlc/scripts/tickets.py:3777 the path-skip regex also strips a leading word like `Node.js`, and the shorter key (e.g. `src/x.py: fix bug` -> `fix-bug`) can now match an unrelated ticket folder slugged `fix-bug`; narrow, but a new false-duplicate path.
- Related closed ticket: T-0675. Read its Outcome before changing the code it touched. Plugin rules and checks: the owning plugin's `AGENTS.md`.

## Acceptance criteria
- The selftest of each changed script (`python3 plugins/sdlc/scripts/tickets.py selftest`, or another script the fix lands in) passes, and the new case fails on the unchanged code (show the run). For `fanout.py` and `dispatch.py`, whose full selftest can exceed 10 minutes, the `check.sh --changed` shard jobs that run it count.
- `bash plugins/sdlc/scripts/check.sh --changed` passes; `git diff --check` is clean.

## Constraints
- The failing test lands with the fix. No em dashes.

## Outcome

2026-12-10 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 7f5b6609ab30
- Changed: see commits
- Commits: 0b4b84f T-0977: close strips only real file paths before matching follow-ups; 8463da1 T-0977: record lane T-0977-t0977
- Check: 1 tickets.py selftest passes and the new case fails on the unchanged code: pass
- Check: 2 `check.sh --changed` passes; `git diff --check` clean: pass
- Follow-up: note: plugins/sdlc/scripts/tickets.py:4112 a bare filename with no... -> notes.md
