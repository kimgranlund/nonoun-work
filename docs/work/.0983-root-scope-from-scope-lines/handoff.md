---
id: T-0983
title: "lanes.py finish counts a root path as named only from the handoff scope lines"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0983-t0983
worktree: ../nonoun-work.worktrees/T-0983-t0983
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
lanes.py finish counts a root path as named only from the handoff scope lines.

## Intent
- Do:
  - First confirm the note below still holds on current main; if it does not, report `already-fixed` with the command that showed it.
  - A root path counts as named only when a scope line of the handoff (Do, or a file-scope line) lists it; a mention in Context, Repro or another quoted line does not permit it. A selftest case: a handoff quoting `.mcp.json` only in Context refuses a stray `.mcp.json`, and one listing it in Do lands it.
- Non-goals: no other behaviour change; no changelog; no version bump.
- Done when: the criteria pass.

## Context
- From `docs/work/NOTES.md` under T-0938, filed by the maintainer on 2026-12-10. The note, verbatim:
  > plugins/sdlc/scripts/lanes.py:1370: a path counts as named when the handoff mentions it anywhere, including a Repro or Context line, so a handoff that merely quotes `.mcp.json` as an example would permit it; matches the stated "unless the handoff lists it" rule.
- Code: `plugins/sdlc/scripts/lanes.py`. Related closed ticket: T-0938; read its Outcome first. Plugin rules and checks: the owning plugin's `AGENTS.md`.

## Acceptance criteria
- `python3 plugins/sdlc/scripts/lanes.py selftest` passes, and the new case fails on the unchanged code (show the run).
- `bash plugins/sdlc/scripts/check.sh --changed` passes; `git diff --check` is clean.

## Constraints
- The failing test lands with the fix. No em dashes.

## Outcome

2026-12-10 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 5b7366ff38eb
- Changed: see commits
- Commits: f6e1569 T-0983: root scope counted only from handoff scope lines; 20483a9 T-0983: record lane T-0983-t0983
- Check: 1 `python3 plugins/sdlc/scripts/lanes.py selftest` passes, and the new case fails on the unchanged ...: pass
- Check: 2 `bash plugins/sdlc/scripts/check.sh --changed` passes; `git diff --check` is clean: pass
- Follow-up: note: plugins/sdlc/scripts/lanes.py:223 the edited docstring line is... -> notes.md
