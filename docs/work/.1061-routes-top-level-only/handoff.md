---
id: T-1061
issue: 212
title: "Folder routes list only top-level work folders"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-17
claimed_by: nonoun-author 2026-12-17
branch: lane/T-1061-t1061
worktree: ../nonoun-work.worktrees/T-1061-t1061
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
Shrink the generated `## Folder routes` block in a consumer's root `AGENTS.md` (loaded into every session) to the top-level work folders, and let each folder's own entry file route to its children. Context review finding D1 (`docs/reports/2026-12-17-context-review.md`, Findings table, `sdlc` D1, [V]).

## Context
- Today the block lists every typed folder under `.sdlc/` and `docs/`: 22 lines in this repo's `AGENTS.md`, about 1,100 tokens with the managed block, and the figure grows with a consumer's folders.
- Code: `render_routes`, `route_sources`, `_routes_for`, `refresh_routes` in `plugins/sdlc/scripts/onboard.py` (near line 1320); `docs_check.py` D-16 and D-17 read the block through `route_sources` and `routes_links`. `tickets.py` `write_roadmap` ends with `onboard.refresh_routes`.
- Target: the block keeps one line per top-level folder (`.sdlc/`, `docs/`). A nested typed folder is reached from its parent's `CONTEXT.md` or `INDEX.md`; where a parent does not link a child folder's entry file today, the check must report it so the route is not lost.
- Bump `ROUTES_VERSION` if the block's shape changes. Refresh this repo's `AGENTS.md` with `onboard.py setup --yes` in the lane.
- Files: `plugins/sdlc/scripts/onboard.py`, `plugins/sdlc/scripts/docs_check.py`, `AGENTS.md`, any `docs/**/CONTEXT.md` or `INDEX.md` that needs a child link, and the onboard and docs_check entries of `docs/references/sdlc-internals.md`.
- outcome metric: route lines in this repo's root `AGENTS.md` block, before: 22.

## Acceptance criteria
- After `python3 plugins/sdlc/scripts/onboard.py setup --yes`, the routes block in `AGENTS.md` holds at most 3 route lines.
- Every typed folder dropped from the block is linked from its parent folder's `CONTEXT.md` or `INDEX.md`: `python3 plugins/sdlc/scripts/docs_check.py --root .` reports 0 errors, and a selftest case (negative control) makes a nested folder whose parent links nothing produce an error.
- `python3 plugins/sdlc/scripts/onboard.py selftest`, `python3 plugins/sdlc/scripts/docs_check.py selftest` and `python3 plugins/sdlc/scripts/tickets.py selftest` exit 0.
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.

## Outcome

2026-12-17 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 3d37757a6348
- Changed: see commits
- Commits: 114c2a8 T-1061: routes block lists top-level folders only
- Check: 1 After `onboard.py setup --yes` the routes block holds at most 3 route lines: pass
- Check: 2 Dropped folders are linked from their parent; `docs_check.py --root .` reports 0 errors and a sel...: pass
- Check: 3 `onboard.py selftest`, `docs_check.py selftest`, `tickets.py selftest` exit 0: pass
- Check: 4 `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0: pass
- Follow-up: note: the redck.py deviations run printed no red-checkpoint line, and no... -> notes.md
- Follow-up: note: docs/work/evals/CONTEXT.md 102 lines and... -> notes.md
