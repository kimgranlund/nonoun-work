---
id: T-1068
issue: 219
title: "plugin-compatibility names hook loss per surface"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-17
claimed_by: nonoun-author 2026-12-17
branch: lane/T-1068-t1068
worktree: ../nonoun-work.worktrees/T-1068-t1068
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
State which plugin hooks do not run on each surface (Codex, a Claude Code cloud session, a Claude Project thread), so a user knows which guards are missing there. Context review findings `sdlc` C-G2 and `rsi` C-G2 (`docs/reports/2026-12-17-context-review.md`, Findings table).

## Context
- `docs/references/plugin-compatibility.md` records Codex hook loss for `rsi` (T-0904) and `plugins/sdlc/HARNESS-NOTES.md` covers Codex for `sdlc`. Neither names project threads or cloud sessions. `sdlc` registers 14 PreToolUse hook commands (11 `block-*` scripts): list them from `plugins/sdlc/hooks/hooks.json` (or the file the manifest names).
- Facts on surfaces come from `plugins/dev-tools/skills/claude-code-projects/references/official-docs.md` and `gotchas.md`; cite them, and mark any claim they do not support [U]. Do not run live probes.
- One home: a surfaces table in `docs/references/plugin-compatibility.md` (plugin, hooks, Codex, cloud session, project thread); `plugins/sdlc/HARNESS-NOTES.md` links to it in one line.
- Files: `docs/references/plugin-compatibility.md`, `plugins/sdlc/HARNESS-NOTES.md`.
- outcome metric: surfaces named for hook loss, before: 1 (Codex).

## Acceptance criteria
- `docs/references/plugin-compatibility.md` has a table row for each plugin that ships hooks, naming its hook count and each of the three surfaces with [V] or [U].
- `grep -c 'plugin-compatibility.md' plugins/sdlc/HARNESS-NOTES.md` is at least 1.
- `python3 plugins/sdlc/scripts/docs_check.py --root .` reports 0 errors.

## Outcome

2026-12-17 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: d55d42ecc5a7
- Changed: see commits
- Commits: ed1f3bc T-1068: plugin-compatibility names hook loss per surface; 66298fa T-1068: record lane T-1068-t1068
- Check: 1 plugin-compatibility.md has a table row for each plugin that ships hooks, naming its hook count a...: pass
- Check: 2 `grep -c 'plugin-compatibility.md' plugins/sdlc/HARNESS-NOTES.md` at least 1: pass
- Check: 3 `python3 plugins/sdlc/scripts/docs_check.py --root .` reports 0 errors: pass
- Follow-up: note: no red-checkpoint deviation lines applied; criteria are doc checks... -> notes.md
