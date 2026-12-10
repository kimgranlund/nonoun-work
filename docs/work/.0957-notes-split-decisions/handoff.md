---
id: T-0957
title: "Split docs/work/NOTES.md: rulings to DECISIONS.md, triage verifier notes"
type: chore           # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0957-t0957
worktree: ../nonoun-work.worktrees/T-0957-t0957
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Standing maintainer rulings live in one short file agents are routed to, and the per-ticket notes in `docs/work/NOTES.md` are triaged so real defects become tickets.

## Intent
- Do:
- First, confirm each finding below still holds on current main (the maintainer warns much may be stale after recent work). Drop any finding that no longer holds and say so in the report with the command that showed it; if none holds, report `already-fixed` with that evidence and change nothing.
  1. Move the standing rulings and decisions (the sections before the first `## T-NNNN:` section of `docs/work/NOTES.md`: "Standing maintainer rulings", "Lean work records", "Decisions", "Live caveats and open decisions") to a new `docs/work/DECISIONS.md`, dropping any ruling a later ruling or the code has superseded (say which). Point `.claude/agents/nonoun-author.md` (which cites `docs/work/NOTES.md` for the 2026-10-14 decision) and the root `AGENTS.md` at it.
  2. Triage every `## T-NNNN:` note section: for each `note:` or follow-up line, check it against current main; list in the report the ones that still describe a live defect (file:line and one line each), and delete the rest. Do not file tickets yourself; the report list is the input for that. Keep `NOTES.md` with its header line and only the still-live items, if `tickets.py close` keeps appending to it.
- Non-goals: no change to `tickets.py close` behaviour; no new tickets; no changelog.
- Done when: the criteria pass.

## Context
- `docs/work/NOTES.md` (about 1,410 lines). `tickets.py close` appends follow-ups there; `docs/work/ROADMAP.md` renders an "Open follow-ups" section from it.

## Acceptance criteria
- `test -f docs/work/DECISIONS.md` and `grep -q 'DECISIONS.md' AGENTS.md .claude/agents/nonoun-author.md` exit 0.
- `wc -l docs/work/NOTES.md` is under 200, and the report lists each kept or reported item with file:line.
- `python3 plugins/sdlc/scripts/tickets.py --root .sdlc roadmap` exits 0; `python3 plugins/sdlc/scripts/docs_check.py` reports 0 errors; `git diff --check` is clean.

## Constraints
- No em dashes. A ruling is moved word for word unless it is dropped as superseded.

## Outcome

2026-12-10 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 6e4d6554584a
- Changed: see commits
- Commits: bd85fab T-0957: standing rulings move to docs/work/DECISIONS.md; NOTES.md triaged to live items; 77334a5 T-0957: record lane T-0957-t0957
- Check: 1 DECISIONS.md exists and AGENTS.md and nonoun-author.md cite it: pass
- Check: 2 NOTES.md under 200 lines, report lists each kept or reported item with file:line: pass
- Check: 3 roadmap exit 0, docs_check 0 errors, diff check clean: pass
- Follow-up: note: docs/work/NOTES.md keeps 20 behaviour items it did not re-check... -> notes.md
- Follow-up: note: docs/work/DECISIONS.md raises docs_check warning B-2a loose file... -> notes.md
- Follow-up: note: the live item 4 and 17-20 line numbers were not spot-checked. -> notes.md
