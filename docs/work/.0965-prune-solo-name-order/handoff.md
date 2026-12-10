---
id: T-0965
title: "dispatch.py prune_solo_name orders as plugins/sdlc/AGENTS.md says"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0965-t0965
worktree: ../nonoun-work.worktrees/T-0965-t0965
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`dispatch.py`'s solo-name pruning picks the record the sdlc rules say it should, not the newest by file mtime.

## Intent
- Do:
- First confirm each item still holds on current main (it was found by the T-0957 triage on 2026-12-10). Drop an item that no longer holds and name the command that showed it; if none holds, report `already-fixed`.
  1. `plugins/sdlc/scripts/dispatch.py:1775` (`prune_solo_name`) orders by `st_mtime`, against the rule at `plugins/sdlc/AGENTS.md:26`. Make it follow the rule, with a selftest case where mtime order and the rule's order differ, and a negative control.
- Non-goals: no other dispatch change; no changelog.
- Done when: the criteria pass.

## Context
- Found by the T-0957 NOTES.md triage; the item text is in `docs/work/NOTES.md` under its source ticket heading. `plugins/sdlc/AGENTS.md` holds the sdlc rules and checks.
- Related closed tickets: T-0786 (steps.py solo_report ranks by runs.jsonl order, never mtime), T-0750. Read their Outcome before changing the code they touched.

## Acceptance criteria
- `python3 plugins/sdlc/scripts/dispatch.py selftest` passes, and the new case fails on the unchanged code (show the run).
- `bash plugins/sdlc/scripts/check.sh --changed` passes; `git diff --check` is clean.

## Constraints
- The failing test lands with the fix. No em dashes.

## Outcome

2026-12-10 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 8b632b7f395b
- Changed: see commits
- Commits: 94f1840 T-0965: dispatch.py prune_solo_name ranks by runs.jsonl order, never mtime; f919ada T-0965: record lane T-0965-t0965
- Check: 1 `python3 plugins/sdlc/scripts/dispatch.py selftest` passes, and the new case fails on the unchang...: pass
- Check: 2 `bash plugins/sdlc/scripts/check.sh --changed` passes; `git diff --check` is clean: pass
