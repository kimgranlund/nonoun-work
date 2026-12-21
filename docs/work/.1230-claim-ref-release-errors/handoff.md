---
id: T-1230
issue: 565
title: "bug: sdlc: a failed claim ref delete leaves release half done with a bare error"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1230-t1230
worktree: ../nonoun-work.worktrees/T-1230-t1230
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
When GitHub refuses or loses a claim ref request, `claim`, `release` and `close` say what state is left and how to recover.

## Context
T-1185 (#495) gave follow-up id refs an exact outcome. Its verifier probed the claim ref with a fake `gh`. In `release` (`tickets.py` 2720) a 404 or an unapplied 502 on the DELETE prints only the `gh` error. The issue already reads `status:ready`, the local handoff is released and the remote `refs/sdlc/claims/<id>` stays; a second `release` says `not claimed; nothing written`, and only `claim --handover --reason` recovers. An applied 502 reads as a failure though the ref is gone. The last step of `close` (5016) recovers on a rerun but does not name the ref or say the issue is closed. Read, not reproduced: `create_ref` treats any 422 on a POST as held by another session, and a lost claim POST can leave a claim ref behind.

## Acceptance criteria
- [ ] With the fake `gh`, a 403, a 404, an unrelated 422, an unapplied 502 and an applied 502 on the claim DELETE each name the ref, the state already written and the recovery command, in `release` and in `close`.
- [ ] After each refusal in `release`, a rerun of `release` finishes the job, or the printed command does.
- [ ] The two unreproduced cases are reproduced and fixed, or shown not to happen.
- [ ] `python3 plugins/sdlc/scripts/check.py` and `git diff --check` pass, and CHANGELOG Unreleased names the change.

## Constraints
Local checks only, with fixtures in temporary folders. Never contact real GitHub.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 4c75011ed69d
- Changed: see commits
- Commits: 49371d5 T-1230: a refused or lost claim request says what to do next (#565); 2ee6589 T-1230: record lane T-1230-t1230
- Check: 1 403, 404, unrelated 422, unapplied 502 and applied 502 on the claim DELETE each name the ref, the...: pass
- Check: 2 After each refusal in `release`, a rerun of `release` finishes the job, or the printed command does: pass
- Check: 3 The two unreproduced cases are reproduced and fixed, or shown not to happen: pass
- Check: 4 `python3 plugins/sdlc/scripts/check.py` and `git diff --check` pass, and CHANGELOG Unreleased nam...: pass
- Follow-up: decide: plugins/sdlc/scripts/tickets.py:5078: close with a failed claim... -> notes.md
- Follow-up: decide: release with neither side claimed now exits 0 in the github store... -> notes.md
- Follow-up: note: UNVERIFIED on real GitHub the constraint forbids it: the exact... -> notes.md
- Follow-up: note: redck.py deviations printed no process deviation: lines. -> notes.md
