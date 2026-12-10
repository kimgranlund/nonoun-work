---
id: T-0972
title: "dispatch.py record --update accepts only a resumed builder or solo"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0972-t0972
worktree: ../nonoun-work.worktrees/T-0972-t0972
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
dispatch.py record --update accepts only a resumed builder or solo.

## Intent
- Do:
  - First confirm the note below still holds on current main; if it does not, report `already-fixed` with the command that showed it.
  - Restrict `record --update` to the roles that resume (builder, ui-designer, solo), or keep the original `result_sha256` in the attempt, so a verifier result rewritten by hand is not re-recorded as a fresh pass. Pick the one the code supports with least change and say why.
- Non-goals: no other behaviour change; no changelog; no version bump.
- Done when: the criteria pass.

## Context
- From `docs/work/NOTES.md` under T-0714, filed by the maintainer on 2026-12-10. The note, verbatim (paths updated from `plugins/sdlc-lite/`; line numbers may have drifted):
  > plugins/sdlc/scripts/dispatch.py:1868: decide: `record --update` accepts any completed attempt of any role, not only a resumed builder or ui-designer, and checks only report format; a hand-edited verifier fail rewritten to pass would be accepted and get a fresh `result_sha256` in the attempt (runs.jsonl keeps the original sha, and nothing compares the sha to the file today, so this adds no new capability over editing the file). Consider restricting `--update` to builder and solo, or leaving the old sha in the attempt.
- Related closed ticket: T-0714. Read its Outcome before changing the code it touched. Plugin rules and checks: the owning plugin's `AGENTS.md`.

## Acceptance criteria
- The selftest of each changed script (`python3 plugins/sdlc/scripts/dispatch.py selftest`, or another script the fix lands in) passes, and the new case fails on the unchanged code (show the run). For `fanout.py` and `dispatch.py`, whose full selftest can exceed 10 minutes, the `check.sh --changed` shard jobs that run it count.
- `bash plugins/sdlc/scripts/check.sh --changed` passes; `git diff --check` is clean.

## Constraints
- The failing test lands with the fix. No em dashes.

## Outcome

2026-12-10 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 64caa87de7da
- Changed: see commits
- Commits: e41f685 T-0972: record --update accepts only a resumed builder or solo; 00b8f7b T-0972: record lane T-0972-t0972
- Check: 1 dispatch.py selftest passes and the new case fails on the unchanged code: pass
- Check: 2 `bash plugins/sdlc/scripts/check.sh --changed` passes; `git diff --check` clean: pass
- Follow-up: note: plugins/sdlc/scripts/dispatch.py:7 the usage line for record... -> notes.md
