---
id: T-1133
issue: 333
title: "architect: exercise resource budgets at both boundaries"
type: chore           # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1122, T-1130]  # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1133-t1133
worktree: ../nonoun-work.worktrees/T-1133-t1133
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
budget_usd: 30
---

## Goal
Make the resource-budget example executable. Measure the first rejection point and side effects for identical synthetic cases at the producer and consumer.

## Context
Follow-up to #320 and #313. #329 has landed. Use its canonical v3 `badge-01` with three visible children. The worked trace in `plugins/sdlc/skills/architect/references/contract-compatibility.md` and the controls in `plugins/sdlc/skills/checks-that-bite/references/resource-budgets.md` describe predicted behavior. The earlier verification checked arithmetic. It did not run a producer and consumer or observe writes.

## Constraints
Read `plugins/sdlc/AGENTS.md`. Keep the example synthetic, deterministic, offline and runnable with the standard library. Preserve the frozen legacy fixture. #327 owns rollback after changes begin. This ticket covers rejection before mutation. Keep native host behavior explicitly unverified.

## Acceptance criteria
- One documented command runs both sides against all original cases and at-limit and one-over pairs for R1–R8. Include total points 1,024/1,025, per-asset pixels 100/101 and unique decoded pixels 150/151.
- Capture actual usage, limit, unit, first rejection stage, diagnostic code and remedy. Measure parse, decode, producer file writes and consumer host writes separately. Rejected cases leave both destinations unchanged.
- Verify raw UTF-8 size before consumer parsing, selection-dependent materialization, one decode per unique asset and every placement per layer. Show the byte-only, per-reference and premature-write controls fail for the intended reason.
- Link the runnable example from both references and distinguish observations from predictions. Record the command, passing result and failing controls.
- `bash plugins/sdlc/scripts/check.sh --changed "$SDLC_BASE_SHA"`, `python3 plugins/sdlc/scripts/prompt_lint.py`, `python3 scripts/check-packaging.py` and `git diff --check` pass.

## Outcome

2026-12-18 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: bbc73427ee60
- Changed: see commits
- Commits: 65de05f T-1133: architect resource budget example exercised at both boundaries; 88a08af T-1133: record lane T-1133-t1133
- Check: 1 One documented command runs both sides against all original cases and at-limit and one-over pairs...: pass
- Check: 2 Capture usage, limit, unit, stage, code, remedy; measure parse, decode, producer file writes and ...: pass
- Check: 3 Verify raw UTF-8 size before consumer parsing, selection-dependent materialization, one decode pe...: pass
- Check: 4 Link the runnable example from both references; distinguish observations from predictions; record...: pass
- Check: 5 Gates: pass
- Follow-up: note: plugins/sdlc/skills/checks-that-bite/references/resource-budgets.md... -> notes.md
- Follow-up: note: the character-count form of R1 has no --fault mode and is... -> notes.md
- Follow-up: note: plan gate issue #333 step 1, plain run exits 0, both sides agree on... -> notes.md
- Follow-up: note: plan gate N1, D1, G1, A2, A5 covered; every rejection reports... -> notes.md
- Follow-up: note: plan gate exact boundary pairs, independent expectations: met -> notes.md
- Follow-up: note: plan gate existing output file left unchanged on reject: met -> notes.md
- Follow-up: note: plan gate step 2 faults and self-test: met -> notes.md
- Follow-up: note: plan gate document commands and observed differences in both... -> notes.md
- Follow-up: note: issue #313 Met items: byte boundary and one over before parsing... -> notes.md
- Follow-up: note: layout fit, plugins/sdlc/AGENTS.md:11: fits -> notes.md
