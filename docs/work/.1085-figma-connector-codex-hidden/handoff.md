---
id: T-1085
issue: 239
title: "Hide make-figma-agent-connector from Codex implicit invocation"
type: bug             # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1085-t1085
worktree: ../nonoun-work.worktrees/T-1085-t1085
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`design:make-figma-agent-connector` is hidden from implicit invocation in Codex as it already is in Claude Code.

## Context
- The skill sets `disable-model-invocation: true` (user-only in Claude Code) but has no `agents/openai.yaml`, so Codex still offers it to the model. It is the only one of 19 hidden skills without the Codex policy; the other 18 follow the council-convene pattern.
- `python3 plugins/dev-tools/skills/author-cross-harness-plugins/scripts/validate_cross_harness.py plugins/design` reports: `make-figma-agent-connector: Claude is human-only but Codex agents/openai.yaml does not set allow_implicit_invocation: false`.
- Found in the 2026-12-18 Codex compatibility sweep; present since the plugin was added (T-0791).

## Do
- Add `plugins/design/skills/make-figma-agent-connector/agents/openai.yaml` with `policy: allow_implicit_invocation: false`, copying the shape of an existing one (for example `plugins/rsi/skills/council-convene/agents/openai.yaml`).

## Acceptance criteria
- `validate_cross_harness.py plugins/design` no longer reports the `make-figma-agent-connector` visibility error.
- Every skill with `disable-model-invocation: true` under `plugins/` has an `agents/openai.yaml` that sets `allow_implicit_invocation: false` (a loop over `grep -l` exits 0 with no MISSING line).
- `python3 scripts/check-packaging.py` prints `PASS`.

## Outcome

2026-12-18 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 53c30a19f75c
- Changed: see commits
- Commits: 797ae7f T-1085: hide make-figma-agent-connector from Codex implicit invocation; b47796e T-1085: record lane T-1085-t1085
- Check: 1 `validate_cross_harness.py plugins/design` no longer reports the `make-figma-agent-connector` vis...: pass
- Check: 2 Every skill with `disable-model-invocation: true` under `plugins/` has an agents/openai.yaml sett...: pass
- Check: 3 `python3 scripts/check-packaging.py` prints `PASS`: pass
- Follow-up: note: plugins/design/skills/make-figma-agent-connector/SKILL.md still... -> notes.md
