---
id: T-1063
issue: 214
title: "Stage counts leave the tracked entry files"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-17
claimed_by: nonoun-author 2026-12-17
branch: lane/T-1063-t1063
worktree: ../nonoun-work.worktrees/T-1063-t1063
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
Stop tracked entry files from changing on every ticket claim and close: take the live stage counts out of `.sdlc/CONTEXT.md` and `docs/work/CONTEXT.md` and leave them in the generated roadmap. Context review finding D4 (`docs/reports/2026-12-17-context-review.md`, Findings table, `sdlc` D4, [V]).

## Context
- `tickets.py roadmap` (run by `new`, `claim` and `close`) rewrites the router's `## Stages` lines in `.sdlc/CONTEXT.md` and the `Stages:` line (`stage_count_line`, T-0671) in the work-root entry `docs/work/CONTEXT.md`. Each claim and close therefore changes two tracked files the user never asked to edit (`git log -- .sdlc/CONTEXT.md` shows one commit per claim and close).
- The counts stay available: `docs/work/ROADMAP.md` is generated and already carries the open tickets and a `Closed:` line; put the full stage counts there (or keep them there only) and let the entry files say where to find them.
- T-0671 tied the two count lines together; read its handoff (`docs/work/.0671-*/handoff.md`) and keep its intent (one source for the counts).
- Several selftest cases in `plugins/sdlc/scripts/tickets.py` assert `## Stages` in the router (near lines 7850, 7942, 7951, 8206, 8221); update them to the new home.
- Files: `plugins/sdlc/scripts/tickets.py`, `plugins/sdlc/scripts/onboard.py` if it renders the router text, `plugins/sdlc/scripts/fanout.py` (its T-0565 selftest asserts the router), `plugins/sdlc/skills/handoff-format/SKILL.md`, `plugins/sdlc/skills/ticket/references/layout-and-router.md`, `docs/specs/repo-onboarding/icm-layout.md`, `.sdlc/CONTEXT.md`, `docs/work/CONTEXT.md`, `docs/work/ROADMAP.md`, the tickets entry of `docs/references/sdlc-internals.md`.
- Replan 2026-12-17 (the one replan): the solo found the four files above outside the first Files list, and criterion 3's `grep -c` exits 1 on a correct tree; the criterion now reads `! grep -q`.
- outcome metric: tracked entry files changed by one `tickets.py claim` plus `close`, before: 2.

## Acceptance criteria
- A selftest case in `python3 plugins/sdlc/scripts/tickets.py selftest` runs `new`, `claim` and `close` on a fixture and asserts that `.sdlc/CONTEXT.md` and the work-root `CONTEXT.md` are byte-identical before and after `claim` and `close`, while the roadmap's stage counts change.
- `python3 plugins/sdlc/scripts/tickets.py selftest` and `python3 plugins/sdlc/scripts/onboard.py selftest` exit 0.
- After `python3 plugins/sdlc/scripts/tickets.py --root .sdlc roadmap` in the lane, `! grep -q 'done: \|done [0-9]' .sdlc/CONTEXT.md docs/work/CONTEXT.md` exits 0, and `docs/work/ROADMAP.md` shows the counts under `## Stages`.
- `python3 plugins/sdlc/scripts/tickets.py --root .sdlc check` and `python3 plugins/sdlc/scripts/docs_check.py --root .` report 0 errors.
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.

## Outcome

2026-12-17 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 8895932ae218
- Changed: see commits
- Commits: 8976185 T-1063: Stage counts leave the tracked entry files; e34e655 T-1063: stage counts leave the tracked entry files
- Check: 1 selftest case asserting both entry files byte-identical across claim and close while roadmap stag...: pass
- Check: 2 `tickets.py selftest` and `onboard.py selftest` exit 0: pass
- Check: 3 after `tickets.py --root .sdlc roadmap`, `! grep -q 'done: \|done [0-9]' .sdlc/CONTEXT.md docs/wo...: pass
- Check: 4 `tickets.py --root .sdlc check` and `docs_check.py --root .` report 0 errors: pass
- Check: 5 `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0: pass
- Follow-up: note: Running criterion 3's tickets.py --root .sdlc roadmap in the lane... -> notes.md
- Follow-up: note: check warnings T-1061, T-1062, T-1063, T-1069 and others "open but... -> notes.md
