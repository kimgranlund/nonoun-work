---
id: T-1154
issue: 354
title: "chore: sdlc: fix ShellCheck 0.12 pipefail warnings"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1154-t1154
worktree: ../nonoun-work.worktrees/T-1154-t1154
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Pass the existing warning-level lint check on ShellCheck 0.11.0 and 0.12.0 while preserving benchmark counts and lane decisions.

## Context
The final acceptance run skipped ShellCheck because it was absent from PATH. Running it separately at `d2276f39` exposed SC2337 in [bench-summary.sh](https://github.com/kimgranlund/nonoun-work/blob/d2276f39f104fb56c858837387c9371fda06eaa2/plugins/sdlc/scripts/bench-summary.sh#L24) and [run.sh](https://github.com/kimgranlund/nonoun-work/blob/d2276f39f104fb56c858837387c9371fda06eaa2/plugins/sdlc/scripts/run.sh#L393). The same diagnostics occur on v1.0.59. An early successful grep can close the pipe before its producer finishes under `pipefail`. A production miscount or lane failure has not been observed.

## Reproduction
1. Start from a clean checkout and put an isolated ShellCheck 0.11.0 binary on PATH.
2. Record `shellcheck --version`.
3. Run `shellcheck --severity=warning plugins/sdlc/scripts/*.sh plugins/sdlc/hooks/*.sh`.
4. Repeat with ShellCheck 0.12.0.

The first run exited 0. The second exited 1 with the two SC2337 warnings.

## Acceptance criteria
- The same command exits 0 under both versions. Keep the severity threshold, `pipefail` and normal lint registration. Avoid suppressions.
- Benchmark fixtures count only an exact passing verdict once per step. Lane fixtures preserve the latest recorded lane, refusal status and override behavior.
- Run the fast suite with 0.12.0 on PATH and verify the ShellCheck job actually ran. Record both versions and command results.

## Outcome

2026-12-19 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 8af0478f7fed
- Changed: see commits
- Commits: 717981a T-1154: ShellCheck 0.12 SC2337 fixes with bench and lane fixtures; 18f04ed T-1154: record lane T-1154-t1154
- Check: 1 Same lint command exits 0 under 0.11.0 and 0.12.0, severity/pipefail/registration kept, no suppre...: pass
- Check: 2 Bench fixtures count an exact pass once per step; lane fixtures keep latest lane, refusal and ove...: pass
- Check: 3 Fast suite with 0.12.0 on PATH, ShellCheck job actually ran, versions and results recorded: pass
- Check: 4 Plan gates from the issue #354 plan comment (step 1 and 2 criteria): pass
- Follow-up: decide: plugins/sdlc/scripts/bench-summary.sh:22: note: the builder reports... -> notes.md
- Follow-up: note: the 0.12.0 binary was supplied by the builder not installed... -> notes.md
