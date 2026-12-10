---
id: T-0974
title: "fanout.py land never accepts a verifier pass left from an earlier attempt"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0974-t0974
worktree: ../nonoun-work.worktrees/T-0974-t0974
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
fanout.py land never accepts a verifier pass left from an earlier attempt.

## Intent
- Do:
  - First confirm the note below still holds on current main; if it does not, report `already-fixed` with the command that showed it.
  - Bind the main-checkout fallback in `branch_verdict` to the current build (the lane branch sha or the attempt the pass names), so a pass recorded for an earlier attempt of the same ticket does not land a fresh lane with no verifier.
- Non-goals: no other behaviour change; no changelog; no version bump.
- Done when: the criteria pass.

## Context
- From `docs/work/NOTES.md` under T-0720, filed by the maintainer on 2026-12-10. The note, verbatim (paths updated from `plugins/sdlc-lite/`; line numbers may have drifted):
  > plugins/sdlc/scripts/fanout.py:2550: decide: the new main-checkout fallback in branch_verdict is bound to the ticket slug but not to the current build (no sha or timestamp check). A pass left in main's records dir by an earlier attempt (for example a land that carried a pass into main and then failed its gate) is accepted when a fresh lane for the same ticket holds no verifier and none is committed on the branch. A newer lane-copy or branch result outranks it, a different ticket cannot collide, and the other fallbacks have the same property inside one lane, so it matches the criteria but is the stale-result window the conductor asked about.
- Related closed ticket: T-0720. Read its Outcome before changing the code it touched. Plugin rules and checks: the owning plugin's `AGENTS.md`.

## Acceptance criteria
- The selftest of each changed script (`python3 plugins/sdlc/scripts/fanout.py selftest`, or another script the fix lands in) passes, and the new case fails on the unchanged code (show the run). For `fanout.py` and `dispatch.py`, whose full selftest can exceed 10 minutes, the `check.sh --changed` shard jobs that run it count.
- `bash plugins/sdlc/scripts/check.sh --changed` passes; `git diff --check` is clean.

## Constraints
- The failing test lands with the fix. No em dashes.

## Outcome

2026-12-10 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: bb1d8b824ce6
- Changed: see commits
- Commits: b7016ec T-0974: fanout land refuses a stale verifier pass; 3046caf T-0974: record lane T-0974-t0974
- Check: 1 Selftest of the changed script passes, and the new case fails on the unchanged code: pass
- Check: 2 `bash plugins/sdlc/scripts/check.sh --changed` passes; `git diff --check` is clean: pass
- Follow-up: note: plugins/sdlc/scripts/fanout.py:2567 branch_born returns None when... -> notes.md
