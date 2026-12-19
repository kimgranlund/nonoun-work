---
id: T-1130
issue: 329
title: "sdlc references: one badge-01 definition and resource-budget pointer"
type: chore           # feature | bug | chore | spike | idea
status: claimed       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1130-t1130
worktree: ../nonoun-work.worktrees/T-1130-t1130
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
One shared description of the synthetic item `badge-01` across the sdlc skill references, so a reader who follows it from one rubric to the next sees the same layers.

## Context
- Source: found by the factory while landing T-1096, T-1098, T-1121 and T-1122 (Codex planning gap report, 2026-12-18).
- `plugins/sdlc/skills/plan-verification/references/pipeline-fidelity.md` line 8 describes `badge-01` with one text layer; `minimum-outcome.md` line 25 counts 3 visible children.
- `plugins/sdlc/skills/checks-that-bite/references/simulated-vs-native.md` lines 29 and 43 give it four text layers (six new objects); `empty-success.md` line 8 gives one text layer `label`; `rollback-retry.md` and `resource-budgets.md` reuse the id.
- `plan-verification/references/minimum-outcome.md` line 136 still says resource limits are "tracked" elsewhere (#320 note), but T-1122 landed them in `plugins/sdlc/skills/architect/references/contract-compatibility.md` (Resource budgets) and `checks-that-bite/references/resource-budgets.md`.
- Read `plugins/sdlc/AGENTS.md`. Examples stay synthetic.

## Do
- Pick one canonical `badge-01` definition (the pipeline-fidelity one is the source the others cite) and make each reference that uses it agree, or give a variant its own id (for example `badge-04`) where a rubric needs more layers.
- Point minimum-outcome.md's resource-limits line at the T-1122 sections.

## Acceptance criteria
- Every `badge-01` description in `plugins/sdlc/skills/` names the same layer set, or each differing variant carries its own id: `grep -rn 'badge-01' plugins/sdlc/skills` shows no conflicting layer counts.
- `minimum-outcome.md` links the resource budgets section instead of saying they are tracked elsewhere.
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA`, `python3 scripts/check-packaging.py` and `git diff --check` pass.
