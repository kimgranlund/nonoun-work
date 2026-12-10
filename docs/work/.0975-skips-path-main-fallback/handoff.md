---
id: T-0975
title: "skips.md readers fall back to the main checkout when the lane twin lacks the file"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0975-t0975
worktree: ../nonoun-work.worktrees/T-0975-t0975
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
skips.md readers fall back to the main checkout when the lane twin lacks the file.

## Intent
- Do:
  - First confirm the note below still holds on current main; if it does not, report `already-fixed` with the command that showed it.
  - For reads, `skips_path` (or its readers) falls back to the main checkout file when the lane twin folder exists but its `skips.md` does not, so an uncommitted approval or lane override in main is honoured. Writes stay where T-0787 put them.
- Non-goals: no other behaviour change; no changelog; no version bump.
- Done when: the criteria pass.

## Context
- From `docs/work/NOTES.md` under T-0787, filed by the maintainer on 2026-12-10. The note, verbatim (paths updated from `plugins/sdlc-lite/`; line numbers may have drifted):
  > plugins/sdlc/scripts/steps.py:1110-1120: decide: readers do not find skips.md lines written in the old location. `skips_path` returns the lane twin whenever its folder exists, not when the file exists. A probe (main checkout plus a lane listing T-0004, main's `skips.md` holding `- lane: full ...`, `step cap approved: plan.md: me: why`, `lane override: solo`, uncommitted, none in the lane) printed `step_cap_approved ... False`, and `steps.py lane` ignored the old override and wrote only to the lane's `skips.md`. This affects only in-flight tickets whose old lines are uncommitted in main (committed ones are in the lane's copy too); the effect is a re-decided lane or a re-asked approval, not data loss. A fallback to the main file when the lane twin lacks it, for reads, would close it.
- Related closed ticket: T-0787. Read its Outcome before changing the code it touched. Plugin rules and checks: the owning plugin's `AGENTS.md`.

## Acceptance criteria
- The selftest of each changed script (`python3 plugins/sdlc/scripts/steps.py selftest`, or another script the fix lands in) passes, and the new case fails on the unchanged code (show the run). For `fanout.py` and `dispatch.py`, whose full selftest can exceed 10 minutes, the `check.sh --changed` shard jobs that run it count.
- `bash plugins/sdlc/scripts/check.sh --changed` passes; `git diff --check` is clean.

## Constraints
- The failing test lands with the fix. No em dashes.

## Outcome

2026-12-10 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: a21518537bc6
- Changed: see commits
- Commits: 4e493bf T-0975: skips.md readers fall back to the main checkout; 1229d89 T-0975: record lane T-0975-t0975
- Check: 1 steps.py selftest passes and the new case fails on the unchanged code: pass
- Check: 2 check.sh --changed passes; git diff --check clean: pass
- Follow-up: note: plugins/sdlc/scripts/dispatch.py:729 and :1113 readers have no... -> notes.md
