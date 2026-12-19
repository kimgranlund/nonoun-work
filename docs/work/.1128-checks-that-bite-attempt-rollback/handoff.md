---
id: T-1128
issue: 327
title: "checks-that-bite: verify rollback, recovery and retry"
type: chore           # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: [T-1130]    # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1128-t1128
worktree: ../nonoun-work.worktrees/T-1128-t1128
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
budget_usd: 30
---

## Goal
A runnable failure-injection example proves that failed imports remove only their own effects and a retry yields exactly one complete result.

## Context
Follow-up to #259 and #271 (T-1096). #319 added explicit verdicts. Depends on #329 (T-1130). Once it lands, use the reconciled `badge-01` definition from #273 and #319 for the executable rollback example. Verify that cleanup preserves the shared `star.svg` and its other consumers. #329 owns the cross-reference and layer-count corrections.

Read `plugins/sdlc/AGENTS.md` and the implementation plan in this issue’s comments. Keep examples synthetic and project-neutral.

## Constraints
Use a deterministic synthetic document. Keep native Undo explicitly outside the demonstrated claim. Reuse the existing references in `plugins/sdlc/skills/checks-that-bite/` and `plugins/sdlc/skills/plan-verification/`. Avoid changing the general runner or introducing host dependencies.

## Acceptance criteria
- Inject failure before creation, midway and during commit. Compare each post-error document with the baseline, including order, selection, user-owned objects and shared asset references.
- Fail cleanup once. Report exact residual IDs and an actionable recovery path, execute it, then retry. Assert one complete result, no residual failed-attempt objects and an intact shared asset.
- Disable cleanup on the midway case. The expected error still occurs and the document assertion fails. The references agree on fixture identity, object counts and observed versus simulated behavior.
- Link the runnable example from the relevant skill reference. Record the exact commands, observed results, failing control and any remaining unverified behavior for independent review.
- `bash plugins/sdlc/scripts/check.sh --changed "$SDLC_BASE_SHA"`, `python3 plugins/sdlc/scripts/prompt_lint.py`, `python3 scripts/check-packaging.py` and `git diff --check` pass.

## Outcome

2026-12-18 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 5057a20cfcfb
- Changed: see commits
- Commits: 1adfa0c T-1128: checks-that-bite rollback, recovery and retry proof; 525baf2 T-1128: record lane T-1128-t1128
- Check: 1 Inject failure before creation, midway and during commit; compare each post-error document with t...: pass
- Check: 2 Fail cleanup once; report exact residual IDs and recovery path, execute it, retry; assert one com...: pass
- Check: 3 Disable cleanup on the midway case: expected error still occurs, document assertion fails; refere...: pass
- Check: 4 Link the runnable example from the relevant skill reference; record exact commands, observed resu...: pass
- Check: 5 `check.sh --changed`, `prompt_lint.py`, `check-packaging.py`, `git diff --check` pass: pass
- Follow-up: note: no builder or solo report exists in the artifacts dir and the... -> notes.md
- Follow-up: note: plugins/sdlc/skills/checks-that-bite/references/rollback-retry.md:8... -> notes.md
- Follow-up: note: the proof's retry and negative-control rows execute in the default... -> notes.md
- Follow-up: note: plan gate 1 read #329 definition, four objects, fill is a property... -> notes.md
- Follow-up: note: plan gate 2 stdlib script in checks-that-bite/scripts, seeded prior... -> notes.md
- Follow-up: note: plan gate 3 fail one deletion after partial cleanup, reported ids... -> notes.md
- Follow-up: note: plan gate 4 cleanup disabled on midway: error-only passes, state... -> notes.md
- Follow-up: note: plan gate 5 independent verdicts for all boundaries, failed... -> notes.md
- Follow-up: note: plan gate 6 build report with the actual command, output and... -> notes.md
