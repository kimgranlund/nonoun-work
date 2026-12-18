---
id: T-1086
issue: 240
title: "Adapt brand-design and design skills to Codex for Claude-only tokens"
type: chore           # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1086-t1086
worktree: ../nonoun-work.worktrees/T-1086-t1086
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Codex runs brand-design and design skills correctly where their bodies use the Claude Code placeholders `${CLAUDE_PLUGIN_ROOT}` and `$ARGUMENTS`.

## Context
- `validate_cross_harness.py` reports 37 such lines in brand-design (23 `${CLAUDE_PLUGIN_ROOT}`, 14 `$ARGUMENTS`) and 3 in design (2 `$ARGUMENTS` including `make-figma-agent-connector`, 1 `${CLAUDE_PLUGIN_ROOT}`).
- sdlc solves the same problem with a `**Codex host:**` line at the top of each skill that sends Codex to its adapter for path and argument translation (`plugins/sdlc/skills/sdlc/SKILL.md`).
- `plugins/brand-design/AGENTS.md:43` says how Codex resolves both tokens is unverified. Codex passes `${CLAUDE_PLUGIN_ROOT}` through literally in an MCP config (T-0901 evidence in `docs/references/plugin-compatibility.md`).
- Found in the 2026-12-18 Codex compatibility sweep.

## Do
- In each affected skill, add one short Codex line near the top: `${CLAUDE_PLUGIN_ROOT}` means the plugin root (two levels above this SKILL.md) and `$ARGUMENTS` means the user's request text. Keep Claude Code behaviour unchanged and every skill within its size limit.
- Record the change in each plugin's `AGENTS.md` (brand-design's "Differs from source" list) and replace the "unverified" line at `plugins/brand-design/AGENTS.md:43`.

## Acceptance criteria
- Every skill file that `validate_cross_harness.py` flags for either token in `plugins/brand-design` and `plugins/design` carries the Codex line (a grep loop over the flagged files exits 0).
- `python3 scripts/check-packaging.py` prints `PASS`, and `context_review.py inventory` shows no listing change (descriptions untouched).
- `bash scripts/check-design.sh` reports 0 failed.

## Outcome

2026-12-18 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 9d866dcfa391
- Changed: see commits
- Commits: 070595f T-1086: Codex host line for Claude-only tokens in brand-design and design skills; f0ebea5 T-1086: record lane T-1086-t1086
- Check: 1 Every flagged skill in plugins/brand-design and plugins/design carries the Codex line: pass
- Check: 2 check-packaging PASS and no listing change: pass
- Check: 3 `bash scripts/check-design.sh` reports 0 failed: pass
- Follow-up: decide: plugins/brand-design/AGENTS.md:64: the record says the validator... -> notes.md
- Follow-up: decide: plugins/design/skills/make-figma-agent-connector: the validator... -> notes.md
