---
id: T-0960
title: "sdlc specs and references match the lane, gate-lock and close code"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0960-t0960
worktree: ../nonoun-work.worktrees/T-0960-t0960
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
The sdlc specs and references say what the code does today for lane setup, gate-lock admission, landing, skips.md, lane kinds and settle.

## Intent
- Do:
- First confirm each item still holds on current main (it was found by the T-0957 triage on 2026-12-10). Drop an item that no longer holds and name the command that showed it; if none holds, report `already-fixed`.
  1. `docs/specs/sdlc/lane-lifecycle.md:220`: the setup failure line is `setup: failed rc=<n> (<cmd>)` (lanes.py:328).
  2. `docs/specs/sdlc/gate-lock-admission.md:208`: the cap has a CPU-count default (gate_lock.py:357), not "off unless the operator sets it".
  3. `plugins/sdlc/skills/fanout/references/lane-lifecycle.md:9`: `integration dirty` gains the bookkeeping exception the code applies.
  4. `docs/specs/sdlc/design.md:5` and the `tickets.py:3779` docstring: only an untracked `skips.md` moves.
  5. `docs/references/sdlc-internals.md:145`: the lane kinds list includes `live` (lanes.py:85).
  6. `plugins/sdlc/skills/run-plan/references/run-rules.md:37`: say when settle removes the integration tree, as the code does.
  7. The hand-written `## Other records` text in `.sdlc/CONTEXT.md` and `.sdlc/AGENTS.md` (outside the managed block): replace `plugins/sdlc-lite/` paths with current ones.
- Non-goals: no code change; no changelog; no version bump.
- Done when: the criteria pass.

## Context
- Found by the T-0957 NOTES.md triage; the item text is in `docs/work/NOTES.md` under its source ticket heading. `plugins/sdlc/AGENTS.md` holds the sdlc rules and checks.
- Related closed tickets: T-0692 (lane_setup: its follow-up named lane-lifecycle.md:220), T-0697 (gate_lock CPU-count default), T-0772 (integration bookkeeping exception; skips.md move left undone), T-0758, T-0956 (router hand text kept). Read their Outcome before changing the code they touched.

## Acceptance criteria
- Each kept item: the doc line now matches the code line it names (quote both in the report).
- `grep -n 'plugins/sdlc-lite/' .sdlc/CONTEXT.md .sdlc/AGENTS.md` prints nothing.
- `python3 plugins/sdlc/scripts/docs_check.py` reports 0 errors; `python3 plugins/sdlc/scripts/tickets.py selftest` passes; `git diff --check` is clean.

## Constraints
- No em dashes. Docs only, plus the one docstring in tickets.py.

## Outcome

2026-12-10 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 56df21f7c22c
- Changed: see commits
- Commits: 1407f66 T-0960: sdlc specs and references match the lane, gate-lock and close code; a0c6348 T-0960: record lane T-0960-t0960
- Check: 1 Each kept item: the doc line now matches the code line it names: pass
- Check: 2 `grep -n 'plugins/sdlc-lite/' .sdlc/CONTEXT.md .sdlc/AGENTS.md` prints nothing: pass
- Check: 3 docs_check 0 errors; tickets.py selftest passes; git diff --check clean: pass
