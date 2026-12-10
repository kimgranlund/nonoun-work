---
id: T-0976
title: "messages.py list skips a message it cannot read instead of failing the whole mailbox"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0976-t0976
worktree: ../nonoun-work.worktrees/T-0976-t0976
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
messages.py list skips a message it cannot read instead of failing the whole mailbox.

## Intent
- Do:
  - First confirm the note below still holds on current main; if it does not, report `already-fixed` with the command that showed it.
  - A reader that meets a message stamped with a protocol it does not know (for example `.sdlc/messages/CONTEXT.md` read by an older layout) lists the rest and names the skipped one on stderr, instead of refusing the whole mailbox. Also state the skew rule (every host on a shared mailbox reads the new stamp before the repo is declared) where `docs/specs/repo-onboarding/icm-layout.md:173` covers skew.
- Non-goals: no other behaviour change; no changelog; no version bump.
- Done when: the criteria pass.

## Context
- From `docs/work/NOTES.md` under T-0926, filed by the maintainer on 2026-12-10. The note, verbatim (paths updated from `plugins/sdlc-lite/`; line numbers may have drifted):
  > plugins/sdlc/scripts/messages.py:621 a reader one release back refuses a `CONTEXT.md`-stamped message, and its `list` then fails for the whole mailbox (observed: pre-build `messages.py list` on the declared mailbox printed `protocol is not .sdlc/messages/AGENTS.md`). The design's skew rule (docs/specs/repo-onboarding/icm-layout.md:173) asks only for the dual-read release (T1 to T3), which does not read the new value, so a shared mailbox needs every host on this release before the repo is declared.
- Related closed ticket: T-0926. Read its Outcome before changing the code it touched. Plugin rules and checks: the owning plugin's `AGENTS.md`.

## Acceptance criteria
- The selftest of each changed script (`python3 plugins/sdlc/scripts/messages.py selftest`, or another script the fix lands in) passes, and the new case fails on the unchanged code (show the run). For `fanout.py` and `dispatch.py`, whose full selftest can exceed 10 minutes, the `check.sh --changed` shard jobs that run it count.
- `bash plugins/sdlc/scripts/check.sh --changed` passes; `git diff --check` is clean.

## Constraints
- The failing test lands with the fix. No em dashes.

## Outcome

2026-12-10 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: b7614cfed2fa
- Changed: see commits
- Commits: 2478cd7 T-0976: messages.py list skips an unreadable message; e15df23 T-0976: record lane T-0976-t0976
- Check: 1 Selftest of the changed script passes and the new case fails on the unchanged code: pass
- Check: 2 `check.sh --changed` passes; `git diff --check` is clean: pass
- Follow-up: note: plugins/sdlc/scripts/messages.py cmd_list: only list skips; read... -> notes.md
