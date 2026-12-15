---
id: T-1037
issue: 164
title: "Release CI runs the design gate"
type: chore           # feature | bug | chore | spike | idea
status: ready     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-14
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
The release CI run executes the design gate: `.github/workflows/release-check.yml` runs `bash scripts/check-design.sh` after the sdlc fast check, so a v* tag with a red design skill fails CI.

## Context
- Scope: `.github/workflows/release-check.yml`, `docs/references/release.md` (the CI line), `scripts/check-design.sh` only if a check cannot run on Ubuntu.
- Today CI runs `check-packaging.py` and `check.sh --fast` on ubuntu-24.04 with Node 22 (timeout 15 min). `scripts/check-design.sh` (T-1028) runs 23 checks in about 182 s locally and is not in CI.
- Checks that need headless Chrome or Playwright must skip cleanly on the runner, or the step installs what they need; pick the cheaper one and say which. Keep `timeout-minutes` within 20.
- Prove it with `workflow_dispatch` on a branch (`gh workflow run release-check.yml --ref <branch>`), not a tag. No tag, no push to main.
- outcome metric: the CI job list, before: no design step.

## Acceptance criteria
- (red) The workflow has a step that runs `bash scripts/check-design.sh` and its log on a dispatched run shows `design gate: <n> checks, 0 failed`.
- A dispatched run on the lane branch concludes `success`; the report gives its run id.
- `python3 scripts/check-packaging.py` exits 0.
