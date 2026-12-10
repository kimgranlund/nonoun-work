---
id: T-0966
title: "fanout and dispatch print accurate lines and stream the gate log"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0966-t0966
worktree: ../nonoun-work.worktrees/T-0966-t0966
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Three small output defects in the sdlc scripts are fixed: a misleading roll message, an unsummarized `unmarked:` list, and a gate log read whole into memory.

## Intent
- Do:
- First confirm each item still holds on current main (it was found by the T-0957 triage on 2026-12-10). Drop an item that no longer holds and name the command that showed it; if none holds, report `already-fixed`.
  1. `plugins/sdlc/scripts/fanout.py:2669`: `roll` prints `landing the host branch`; make the line say what roll actually does.
  2. `plugins/sdlc/scripts/dispatch.py:1626`: `record` prints one `unmarked:` line per folder with no summary; add one summary line (count) after them, or replace them with it when there are many.
  3. `plugins/sdlc/scripts/fanout.py:1986` and `:2008` read the whole gate log into memory; read only the tail they use.
  4. Selftest cases for 1 and 2 where the selftest already covers those paths; for 3, a case with a large log.
- Non-goals: no other behaviour change; no changelog.
- Done when: the criteria pass.

## Context
- Found by the T-0957 NOTES.md triage; the item text is in `docs/work/NOTES.md` under its source ticket heading. `plugins/sdlc/AGENTS.md` holds the sdlc rules and checks.
- Related closed tickets: T-0758 (its follow-up named the roll message), T-0558 and T-0764 (unmarked lines). Read their Outcome before changing the code they touched.

## Acceptance criteria
- `python3 plugins/sdlc/scripts/fanout.py selftest` and `python3 plugins/sdlc/scripts/dispatch.py selftest` pass.
- `bash plugins/sdlc/scripts/check.sh --changed` passes; `git diff --check` is clean.

## Constraints
- No em dashes.

## Outcome

2026-12-10 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 702e0e279a10
- Changed: see commits
- Commits: 6462109 T-0966: roll names what it does, record summarizes unmarked folders, gate logs read by tail; ad87022 T-0966: record lane T-0966-t0966
- Check: 1 `python3 plugins/sdlc/scripts/fanout.py selftest` and `python3 plugins/sdlc/scripts/dispatch.py s...: pass
- Check: 2 `bash plugins/sdlc/scripts/check.sh --changed` passes; `git diff --check` is clean: pass
- Follow-up: note: plugins/sdlc/scripts/fanout.py:3564 cover_at also switched to... -> notes.md
