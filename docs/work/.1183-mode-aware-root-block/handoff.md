---
id: T-1183
issue: 395
title: "sdlc: onboard writes a root block that matches the session mode"
type: feature        # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1183-t1183
worktree: ../nonoun-work.worktrees/T-1183-t1183
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A repo onboarded in live or hybrid mode gets a root `AGENTS.md` managed block that describes that mode, so every reader (Codex included, which has no session-agent setting) works the way the declared agent does.

## Intent
- Do: make `onboard.py setup` read the declared session agent back from `.claude/settings.local.json` or `.claude/settings.json` (or `--mode` on `--init`) and render the root block's Work records section for that mode; `check` reports a block whose mode differs from the declared agent.
- Non-goals: changing the factory block's text; changing `agents/live.md`, `agents/hybrid.md` or `agents/factory.md`; changing the talk block; migrating existing repos beyond what a normal `setup` refresh does.
- Done when: the three acceptance criteria below hold, with a selftest case per mode.
- If Do needs more steps than this level allows (L1-L2 3, L3 6, L4 10, L5 15), file two tickets.

## Context
Maintainer question (2026-12-20): how should onboarding work once a project is set up to use the live agent. Finding, checked in `plugins/sdlc/scripts/onboard.py`: `--mode` only chooses the `"agent"` line in settings (`settings_change`, `MODES`); the block renderer never sees it (`run_setup` passes `mode` only to `impl.settings`). So a live repo's root block still says solo is the default for L1 and L2, roles launch with `run.sh`, and tickets go through `sdlc:ticket`, while `plugins/sdlc/agents/live.md` says no tickets, handoffs or roles unless the user asks. In Claude Code the live agent's prompt mostly wins; under Codex the block is the only mode signal.

Wanted shape:
- factory (and no declared agent, and any agent that is not one of the three): today's block, unchanged byte for byte.
- live: the Work records section shrinks to a short note: this repo runs in live mode; the session does the work directly; tickets, lanes and roles stay installed and run only when the user asks for one by name (then the `sdlc:ticket` and lane rules apply as written). Keep the generated-ROADMAP, mailbox and loose-file lines that still hold.
- hybrid: today's section plus one line that L1 and L2 asks are done live and larger, background or `hash_bound` asks go to a ticket and a solo lane.
- The talk block, the precedence line and everything outside Work records stay the same in all modes.
- Bump `TYPED_VERSION` (and the other template versions only if their blocks change) so a refresh rewrites stale blocks; an edited block still needs `--force`.
- `check` prints one line naming the block's mode and, when it differs from the declared agent's mode, a `stale` or mismatch line; keep its exit-status rules as documented.
- Update `plugins/sdlc/skills/onboard/SKILL.md` (the `--mode` row and the setup bullet) and the repo-onboarding spec under `docs/specs/repo-onboarding/` that describes the root block, in the same change.

## Acceptance criteria
- [ ] `python3 -B plugins/sdlc/scripts/onboard.py selftest` passes with new cases: for each mode (factory, hybrid, live) `setup --init --mode M` renders that mode's Work records section; a later plain `setup` keeps it (reads the mode from settings); the factory render is byte-identical to the base render (control); `check` reports a mismatch when settings name live but the block is factory.
- [ ] Running `setup --dry-run` in this repository (agent `nonoun-author`, not one of the three) shows no change to the root block.
- [ ] `python3 plugins/sdlc/scripts/check.py`, `python3 plugins/sdlc/scripts/docs_check.py`, `python3 scripts/check-packaging.py` and `bash plugins/sdlc/scripts/check.sh --changed` pass; CHANGELOG Unreleased names the change (T-1183, #395).

## Constraints
Local checks only, in temporary repositories; never run setup with writes in this checkout. Keep the factory block byte-identical. Keep the talk block's byte-equality check (`check.py` item 62) passing.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 4a9a161b7f01
- Changed: see commits
- Commits: 374e67b T-1183: onboard renders the root block for the declared session mode; dfc477e T-1183: record lane T-1183-t1183
- Check: 1 selftest with a case per mode, plain setup keeps the mode, factory byte-identical control, check ...: pass
- Check: 2 `setup --dry-run` in this repository shows no root block change: pass
- Check: 3 check.py, docs_check.py, check-packaging.py, `check.sh --changed`, CHANGELOG: pass
- Follow-up: decide: plugins/sdlc/scripts/onboard.py:468 decide: the handoff Intent says... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/onboard.py:1317 note: under Codex with no... -> notes.md
