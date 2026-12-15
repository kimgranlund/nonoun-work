---
id: T-1037
issue: 164
title: "Release CI runs the design gate"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-14
claimed_by: nonoun-author 2026-12-14
branch: lane/T-1037-t1037
worktree: ../nonoun-work.worktrees/T-1037-t1037
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
The release CI run executes the design gate: `.github/workflows/release-check.yml` runs `bash scripts/check-design.sh` after the sdlc fast check, so a v* tag with a red design skill fails CI.

## Context
- Scope: `.github/workflows/release-check.yml`, `docs/references/release.md` (the CI line), `scripts/check-design.sh` only if a check cannot run on Ubuntu.
- Today CI runs `check-packaging.py` and `check.sh --fast` on ubuntu-24.04 with Node 22 (timeout 15 min). `scripts/check-design.sh` (T-1028) runs 23 checks in about 182 s locally and is not in CI.
- Checks that need headless Chrome or Playwright must skip cleanly on the runner, or the step installs what they need; pick the cheaper one and say which. Keep `timeout-minutes` within 20.
- The solo pushes nothing and dispatches nothing. Prove the step locally: run the exact step command in a clean clone of the lane (`git clone <lane> <tmp>`, then `bash scripts/check-design.sh` there) and report its last line. The factory dispatches `release-check.yml` on main after landing.
- outcome metric: the CI job list, before: no design step.

## Acceptance criteria
- (red) The workflow has a step that runs `bash scripts/check-design.sh`; `grep -n 'check-design.sh' .github/workflows/release-check.yml` prints it after the `check.sh --fast` step.
- In a clean clone of the lane, `bash scripts/check-design.sh` ends `design gate: <n> checks, 0 failed`; checks that need Chrome or Playwright print a skip line when neither is present, shown by running with `PATH` and the Playwright cache hidden.
- `python3 scripts/check-packaging.py` exits 0.

## Outcome

2026-12-14 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 9173a8ac62e9
- Changed: see commits
- Commits: 563e40e T-1037: bento checks run with the runner's Chrome in CI
- Check: 1 (red) The workflow has a step that runs `bash scripts/check-design.sh` after the `check.sh --fast...: pass
- Check: 2 In a clean clone of the lane, `bash scripts/check-design.sh` ends `design gate: <n> checks, 0 fai...: pass
- Check: 3 `python3 scripts/check-packaging.py` exits 0: pass
- Follow-up: note: plugins/design/skills/ui-showcase-bento/scripts/check-fixtures.mjs:... -> notes.md
- Follow-up: note: plugins/design/AGENTS.md:16 says "keep all three on the next sync"... -> notes.md
