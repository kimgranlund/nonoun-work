---
id: T-1241
issue: 576
title: "context: the decision-questions growth guide asks for a promotion run the evaluator refuses"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1241-t1241
worktree: ../nonoun-work.worktrees/T-1241-t1241
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Following the growth guide produces a gate that can pass.

## Context
T-1214 made `run_suite.py` fail a gate with `min_coverage` when the run has no dev calibration, so a holdout-only run can never pass one. `plugins/context/skills/decision-questions/references/growth.md` still promotes on owner-tier holdout (stage 2) with a `min_coverage` gate and `split: holdout` in its example.

## Acceptance criteria
- [ ] The guide says which split to run so the gate gets its calibration, and why the holdout cases still decide it.
- [ ] The example, built as a suite, passes with that split and fails with `--split holdout`.
- [ ] `validate_questions.py` accepts the guide's example.

## Constraints
Local checks only.

## Outcome

2026-12-21 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 35f0dbf30f4b
- Changed: see commits
- Commits: ebffb97 T-1241: the guide's commands name the gate file, and the test runs them (#576); 2306055 T-1241: the growth guide names the split that lets its gate pass (#576); a6d905d T-1241: record lane T-1241-t1241
- Check: 1 The guide says which split to run and why the holdout cases still decide it: pass
- Check: 2 The example, built as a suite, passes with that split and fails with `--split holdout`: pass
- Check: 3 `validate_questions.py` accepts the guide's example: pass
- Follow-up: note: no builder-.md exists in the artifacts dir; the builder's report... -> notes.md
