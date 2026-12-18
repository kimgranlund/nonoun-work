---
id: T-1088
issue: 242
title: "Live Codex check of placeholders and explicit user-only invocation"
type: spike           # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1088-t1088
worktree: ../nonoun-work.worktrees/T-1088-t1088
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Settle the two Codex unknowns left by T-1087 with a live run: whether a plugin skill's Claude-only placeholders reach the model as literal text, and whether an explicit `$` invocation of a user-only skill runs.

## Context
- `docs/references/plugin-compatibility.md`, section "Validation evidence (2026-12-18, Codex live, trimmed listing, T-1087)", marks explicit `$` invocation of a user-only skill [U].
- T-1086 added a `**Codex host:**` line to 13 brand-design skills and `design:make-figma-agent-connector`, which says `${CLAUDE_PLUGIN_ROOT}` and the `$`-prefixed `ARGUMENTS` placeholder are not expanded by Codex. That claim is from the docs, not observed.
- Method: T-1087's. Use a throwaway git project under the ticket's records dir, `codex plugin marketplace add <lane checkout>` and `codex plugin add <name>@nonoun-work` for the plugins the probes need. Run `codex exec --json -s read-only` probes. Undo with `~/.codex/config.toml` byte-identical to a saved copy.

## Do
- Probe 1: have Codex invoke a visible skill whose body contains `${CLAUDE_PLUGIN_ROOT}` or the arguments placeholder. Record from the JSON log whether the text the model read had it expanded or literal.
- Probe 2: invoke one user-only skill explicitly by `$<skill>` (or the documented Codex explicit form) in `codex exec`, and record whether it loads.
- Add a dated section to `docs/references/plugin-compatibility.md` with each result [V] with its log file, or [U] with why. Update the T-1087 `[U]` line to point at it. Keep logs under the records dir.

## Acceptance criteria
- The new dated section in `docs/references/plugin-compatibility.md` states both results, each [V] with a log file name, or [U] with a reason.
- `~/.codex/config.toml` is byte-identical to its pre-run copy (`cmp` exits 0, recorded in the undo log).
- `python3 plugins/sdlc/scripts/docs_check.py --root .` reports 0 errors.

## Outcome

2026-12-18 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: d4055fdaf879
- Changed: see commits
- Commits: 1a72477 T-1088: live Codex check of placeholders and explicit user-only invocation; 640384f T-1088: record lane T-1088-t1088
- Check: 1 New dated section states both results, each [V] with a log file name, or [U] with a reason: pass
- Check: 2 `~/.codex/config.toml` byte-identical to its pre-run copy (`cmp` exit 0, recorded in undo log): pass
- Check: 3 `python3 plugins/sdlc/scripts/docs_check.py --root .` reports 0 errors: pass
- Follow-up: note: .sdlc/runtime/tasks/1088-codex-placeholder-and-explicit-invoke/42-l... -> notes.md
- Follow-up: note: the doc says the make-brand-stack body is "neither replaced by the... -> notes.md
