---
id: T-0973
title: "steps.py amend and swap take the retag base from the dispatch record, not a builder-writable line"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0973-t0973
worktree: ../nonoun-work.worktrees/T-0973-t0973
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
steps.py amend and swap take the retag base from the dispatch record, not a builder-writable line.

## Intent
- Do:
  - First confirm the note below still holds on current main; if it does not, report `already-fixed` with the command that showed it.
  - The base a red-at-base retag runs at comes from the dispatch-recorded base sha (or the named base must equal it); a `base:` line or a rewritten `base-sha` file naming an older ancestor is refused. Use the reproduction in the note as the selftest case.
- Non-goals: no other behaviour change; no changelog; no version bump.
- Done when: the criteria pass.

## Context
- From `docs/work/NOTES.md` under T-0765, filed by the maintainer on 2026-12-10. The note, verbatim (paths updated from `plugins/sdlc-lite/`; line numbers may have drifted):
  > plugins/sdlc/scripts/steps.py:1106 (base_sha) with :4512 (red_green_at_base): decide: the base the proof runs at is still builder-writable. Observed: a step handoff `base:` line naming an older ancestor (or a rewritten `base-sha` file) is accepted by base_sha when it is an ancestor of HEAD, and no hook protects either file (warn-handoff-edit.sh only warns; block-role-write.sh exempts the builder). In a scratch repo where `flag.txt` exists at ancestor A, is deleted at the real base B and restored by the build, `test -f flag.txt` is red at B (an honest run refuses: "not green at base ... (exit 1)"), but with `base: A` added to the step handoff `steps.py amend` retagged it to `(guard)` and exited 0. What stops it: only that the retagged span must also be green now (a forged base with a span red now is refused as "(guard) red now"), so the forgery needs a span that is red at the real base, green at an older commit and green after the build, and the `base:` line already governs every span's SDLC_BASE_SHA at the same trust level. A cheap hardening, if wanted: take the retag base only from the dispatch-recorded base-sha, or require the named base to equal it.
- Related closed ticket: T-0765. Read its Outcome before changing the code it touched. Plugin rules and checks: the owning plugin's `AGENTS.md`.

## Acceptance criteria
- The selftest of each changed script (`python3 plugins/sdlc/scripts/steps.py selftest`, or another script the fix lands in) passes, and the new case fails on the unchanged code (show the run). For `fanout.py` and `dispatch.py`, whose full selftest can exceed 10 minutes, the `check.sh --changed` shard jobs that run it count.
- `bash plugins/sdlc/scripts/check.sh --changed` passes; `git diff --check` is clean.

## Constraints
- The failing test lands with the fix. No em dashes.

## Outcome

2026-12-10 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 820de97e3d56
- Changed: see commits
- Commits: de07289 T-0973: amend and swap take the retag base from the dispatch record; bbee703 T-0973: record lane T-0973-t0973
- Check: 1 steps.py selftest passes and the new case fails on unchanged code: pass
- Check: 2 `bash plugins/sdlc/scripts/check.sh --changed` passes; `git diff --check` clean: pass
- Follow-up: note: plugins/sdlc/scripts/steps.py:4615 When no dispatch record exists... -> notes.md
