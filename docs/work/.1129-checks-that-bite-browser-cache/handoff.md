---
id: T-1129
issue: 328
title: "checks-that-bite: reproduce browser cache interference"
type: chore           # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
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

## Outcome

2026-12-19 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: f9a619a76af3
- Changed: see commits
- Commits: 2572f1a T-1129: checks-that-bite browser cache interference probe; c6f8aa8 T-1129: record lane T-1129-t1129
- Check: 1 Cacheable and no-store asset on one origin, counts before and after export, contents and fallback...: pass
- Check: 2 Interception on and off under the same conditions, configuration reported, unsupported, unobserve...: pass
- Check: 3 Forced network retrieval with interception off fails the same check, real browser run, engines co...: pass
- Check: 4 Runnable example linked from the skill reference, exact commands, observed results, failing contr...: pass
- Check: 5 Gate commands: pass
- Follow-up: note: plugins/sdlc/skills/checks-that-bite/scripts/cache_probe.py is not... -> notes.md
- Follow-up: note: my run was executed from the venv and browsers the builder left... -> notes.md
- Follow-up: note: plan gate 1 opt-in loopback fixture, warm/cold assets, distinct... -> notes.md
- Follow-up: note: plan gate 2 fresh context per leg, A, B with pass-through routing... -> notes.md
- Follow-up: note: plan gate 3 forced-reload control fails the no-extra-request check... -> notes.md
- Follow-up: note: plan gate "UNSUPPORTED, UNOBSERVED and INCONCLUSIVE never count as... -> notes.md
- Follow-up: note: plan gate "report fresh evidence per engine, no hardcoded universal... -> notes.md
- Follow-up: note: plan gate "Playwright 1.65.3, Chromium 159, Firefox 159, WebKit... -> notes.md
- Follow-up: note: plan gate "proposed commands, bare python3 probe line under set... -> notes.md
- Follow-up: note: source #261 acceptance checks: met -> notes.md
- Follow-up: note: source #271 T-1096: met and preserved -> notes.md
