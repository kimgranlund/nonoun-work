---
id: T-1003
title: "migrate-context leaves a trailing blank line and skips evidence pairs that D-18 then reports"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-12
claimed_by: nonoun-author 2026-12-12
branch: lane/T-1003-t1003
worktree: ../nonoun-work.worktrees/T-1003-t1003
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
`onboard.py migrate-context --apply` leaves no trailing blank line in a `CONTEXT.md` it moves a Contents block out of, and its default handling of a report evidence pair agrees with docs check D-18.

## Context
- Observed on T-0999 (2026-12-12): after `--apply` on this repository, 11 `CONTEXT.md` files ended with an extra blank line and `git diff --check` failed; the solo trimmed them by hand.
- `migrate-context` skips a `docs/reports/<x>/` evidence pair unless `--path` names it (icm-layout.md), but `docs_check.py` then reports the pair as 2 D-18 errors; T-0999 moved `docs/reports/supervisor-live-run` with `--path`.

## Acceptance criteria
- An `onboard.py selftest` gate: a fixture whose `CONTEXT.md` has a Contents block migrates with `git diff --check` clean; a copy of the old code goes red.
- Either D-18 exempts a skipped evidence pair or the dry run names it with the `--path` command to run; one selftest case each way (pass and red).
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.

## Outcome

2026-12-12 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: cd96532e30fb
- Changed: see commits
- Commits: c337be9 T-1003: migrate-context trims the trailing blank line and names skipped evidence pairs; 13d3ab6 T-1003: record lane T-1003-t1003
- Check: 1 onboard.py selftest gate, Contents-block fixture migrates with git diff --check clean, old code red: pass
- Check: 2 dry run names the skipped evidence pair with its --path command, one case each way: pass
- Check: 3 `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0: pass
- Follow-up: note: red-checkpoint deviation tool printed nothing for this artifacts... -> notes.md
