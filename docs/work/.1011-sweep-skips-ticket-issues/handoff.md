---
id: T-1011
issue: 127
title: "issue_sweep skips the issue store's own ticket issues"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-13
claimed_by: nonoun-author 2026-12-13
branch: lane/T-1011-t1011
worktree: ../nonoun-work.worktrees/T-1011-t1011
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
`issue_sweep.py sweep` reports only issues and pull requests that need a person, not the issue store's own ticket issues, which the factory already tracks.

## Context
- Since this repo switched to `ticket_store: github` (2026-12-14), every ticket is an issue labelled `ticket`. The hourly sweep printed `issue #123 own kimgranlund T-1007: ...`, `#124` and `#125` as news after the 2026-12-14 filing; a claim or close relabels the issue and makes it news again.
- `plugins/sdlc/scripts/issue_sweep.py` `sweep` (about line 128) reports every open issue whose fingerprint changed.

## Acceptance criteria
- An `issue_sweep.py selftest` case: an open issue labelled `ticket` is neither printed nor counted as news, on first sight or after a label change; an unlabelled issue and a pull request are still printed as before.
- A mutated copy without the skip fails the new case (red).
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.

## Outcome

2026-12-13 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 89c8b640fc80
- Changed: see commits
- Commits: a28b33f T-1011: issue_sweep skips the issue store's ticket issues; 053a159 T-1011: record lane T-1011-t1011
- Check: 1 selftest case for `ticket`-labelled issues: pass
- Check: 2 mutated copy without the skip fails (red): pass
- Check: 3 `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0: pass
