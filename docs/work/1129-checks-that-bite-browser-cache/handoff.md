---
id: T-1129
issue: 328
title: "checks-that-bite: reproduce browser cache interference"
type: chore           # feature | bug | chore | spike | idea
status: claimed        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1129-t1129
worktree: ../nonoun-work.worktrees/T-1129-t1129
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
budget_usd: 30
---

## Goal
A local, repeatable browser experiment detects when interception changes cache-only retrieval and separates a product defect from a harness effect.

## Context
Follow-up to #261 and #271 (T-1096). #319 added verdict guidance to `plugins/sdlc/skills/checks-that-bite/references/harness-effects.md`. The worked table is illustrative. An independent headless probe found different outcomes across browser engines. The proposal is to preserve a reproducible measurement with explicit scope.

Read `plugins/sdlc/AGENTS.md` and the implementation plan in this issue’s comments. Keep examples synthetic and project-neutral.

## Constraints
Use loopback only, an external Playwright installation and fresh isolated browser contexts. Do not change global browser settings, add required browser dependencies to the standard SDLC gate or use remote assets. Keep general server lifecycle guidance with #304.

## Acceptance criteria
- Serve a cacheable and a no-store asset on the same origin. Record path counts before and after export and check exported contents and fallback behavior independently.
- Repeat with pass-through interception on and off under the same conditions. Report engine, version, mode, harness version, cache settings, asset results and request counts. Distinguish unsupported, unobserved and inconclusive results from passes.
- Force a network retrieval with interception off. The same no-extra-request check must fail. Record at least one real browser run, compare available engines, name any skips and verify teardown.
- Link the runnable example from the relevant skill reference. Record the exact commands, observed results, failing control and any remaining unverified behavior for independent review.
- `bash plugins/sdlc/scripts/check.sh --changed "$SDLC_BASE_SHA"`, `python3 plugins/sdlc/scripts/prompt_lint.py`, `python3 scripts/check-packaging.py` and `git diff --check` pass.
