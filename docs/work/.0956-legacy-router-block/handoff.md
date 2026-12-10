---
id: T-0956
title: "Work routers drop the stale sdlc-lite managed block and keep one home"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0956-t0956
worktree: ../nonoun-work.worktrees/T-0956-t0956
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
An agent that opens the `.sdlc` router or `docs/work/CONTEXT.md` reads only the current ticket state, from one home.

## Intent
- Do:
- First, confirm each finding below still holds on current main (the maintainer warns much may be stale after recent work). Drop any finding that no longer holds and say so in the report with the command that showed it; if none holds, report `already-fixed` with that evidence and change nothing.
  1. Remove the legacy `<!-- sdlc-lite:managed:start ... -->` to `<!-- sdlc-lite:managed:end -->` block from `.sdlc/CONTEXT.md`, `.sdlc/AGENTS.md` and `docs/work/CONTEXT.md` (finding: it sits at line 1 of each and lists T-0816..T-0822 ready, T-0819 claimed and T-0611 blocked, while no ticket is open). Keep any hand-written text outside both blocks.
  2. Make `tickets.py` (the router writer in `plugins/sdlc/scripts/tickets.py`, which reuses onboard.py's managed-block helpers) remove or refuse a legacy `sdlc-lite:managed` block when it regenerates a router, with a selftest case and a negative control. Pick remove-on-regenerate if the code already migrates other legacy shapes; else refuse with a message naming the file.
  3. One home: if `.sdlc/AGENTS.md` and `.sdlc/CLAUDE.md` are still read by any shipped code path, leave them as the forwarders the code writes; if nothing reads them, say so and leave them (deleting them is a separate decision). Do not change the dual-read design (T-0917, T-0925).
- Non-goals: no change to ticket folders, ROADMAP rows or the messages/ router; no changelog; no version bump.
- Done when: the criteria pass.

## Context
- `plugins/sdlc/AGENTS.md` (sdlc rules and checks), `plugins/sdlc/scripts/tickets.py` (router docs around lines 314-340, `find_block`, `wrap_block`), `plugins/sdlc/scripts/onboard.py`.

## Acceptance criteria
- `grep -c 'sdlc-lite:managed' .sdlc/CONTEXT.md .sdlc/AGENTS.md docs/work/CONTEXT.md` prints 0 for each file.
- `python3 plugins/sdlc/scripts/tickets.py --root .sdlc roadmap` leaves no `sdlc-lite:managed` block, and running it twice is a no-op (`git diff --stat` unchanged after the second run).
- The new tickets.py selftest case passes, and fails with the legacy handling removed (show the failing run).
- `bash plugins/sdlc/scripts/check.sh --changed` passes; `git diff --check` is clean.

## Constraints
- No em dashes. Preserve concurrent work in other lanes.

## Outcome

2026-12-10 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 37af485d32d4
- Changed: see commits
- Commits: 88512aa T-0956: tickets.py drops a legacy sdlc-lite router block and refuses a malformed one; routers cleaned; 6858aa6 T-0956: record lane T-0956-t0956
- Check: 1 grep -c 'sdlc-lite:managed' on the three routers prints 0 for each: pass
- Check: 2 `tickets.py --root .sdlc roadmap` leaves no legacy block and is a no-op the second time: pass
- Check: 3 New selftest case passes and fails with the handling removed: pass
- Check: 4 `check.sh --changed` passes and `git diff --check` is clean: pass
- Follow-up: note: .sdlc/CONTEXT.md and .sdlc/AGENTS.md hand text ## Other records... -> notes.md
- Follow-up: note: criterion 1's grep -c span exits 1 on a correct tree; a future... -> notes.md
- Follow-up: note: intent item 3 holds: router_files still writes .sdlc/AGENTS.md... -> notes.md
