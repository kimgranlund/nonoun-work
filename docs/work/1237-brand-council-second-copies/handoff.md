---
id: T-1237
issue: 572
title: "brand-design: the Muse check people run and the convener agents miss the new evidence rules"
type: bug             # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1237-t1237
worktree: ../nonoun-work.worktrees/T-1237-t1237
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Every copy of the council evidence rules from T-1223 gives the same answer.

## Context
T-1223 fixed `scripts/calibration_check_muse.py` and `check-brand-council`. Its builder and verifier named two places left out. `skills/check-brand-council/assets/calibration/check-muse.py`, the copy `assets/calibration/README.md` tells people to run, still accepts words quoted from the brief as the Muse's own refusal (M6). The four `agents/*-convener.md` files summarize after an UNMEASURED seat with no minimum of two valid reports, and their step 4 still says a bench is too small for a third opinion.

## Acceptance criteria
- [ ] The approval, quote and `Positioning is locked.` transcripts from T-1223's selftest score 5 of 6 with `check-muse.py`; the base scores 6 of 6.
- [ ] One matcher is the source of both scripts, or a selftest fails when they differ.
- [ ] The README table and the recorded Halcyon runs state the scores the shipped matcher gives (runs 2 and 3 score 5 of 6 today).
- [ ] The four convener agents state the zero, one and two-report outcomes of `check-brand-council` step 5.
- [ ] Every `plugins/brand-design/scripts/*.py selftest` and `python3 scripts/check-packaging.py` pass.

## Constraints
Local checks only.
