---
id: T-1033
issue: 160
title: "wireframe-review corpus-graph and implementation-ownership checks fail on main"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-14
claimed_by: nonoun-author 2026-12-14
branch: lane/T-1033-t1033
worktree: ../nonoun-work.worktrees/T-1033-t1033
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
wireframe-review's `check-corpus-graph.mjs` and `check-implementation-ownership.mjs` pass on main, and the design gate runs them again.

## Context
- Scope: `plugins/design/skills/wireframe-review/`, `scripts/check-design.sh` (remove the two `SKIPS` rows), `plugins/design/AGENTS.md`.
- Both fail on main today: `node scripts/check-corpus-graph.mjs` reports broken local links in its `errors` list; `node scripts/check-implementation-ownership.mjs` throws `AssertionError: Missing implementation anatomy`. T-1028 found them red at base and listed them in `scripts/check-design.sh` `SKIPS`.
- Fix the corpus or the contract the check reads, not the check, unless the check is wrong; say which in the report. The skill is synced from the MacBook copy: record the change in its `plugins/design/AGENTS.md` differs-from-source text.

## Acceptance criteria
- `cd plugins/design/skills/wireframe-review && node scripts/check-corpus-graph.mjs` and `node scripts/check-implementation-ownership.mjs` exit 0.
- `scripts/check-design.sh` has no `SKIPS` row for either, and `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` runs both and exits 0.

## Outcome

2026-12-14 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 847e993bb48e
- Changed: see commits
- Commits: 0ec142c T-1033: wireframe-review corpus-graph and implementation-ownership checks pass; the design gate runs them; ae1d9cb T-1033: record lane T-1033-t1033
- Check: 1 Both wireframe-review checks exit 0: pass
- Check: 2 check-design.sh has no SKIPS row for either, and the gate runs both and exits 0: pass
- Follow-up: note: plugins/design/AGENTS.md wireframe-review row records the T-1033... -> notes.md
- Follow-up: note: references/review-patterns.md and assets/recipes/review-patterns -> notes.md
