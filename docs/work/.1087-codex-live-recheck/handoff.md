---
id: T-1087
issue: 241
title: "Live Codex check of the trimmed listing"
type: chore           # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1085]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1087-t1087
worktree: ../nonoun-work.worktrees/T-1087-t1087
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A fresh Codex session shows the marketplace as the 1.0.55 trim intends: visible skills listed, user-only skills absent from implicit discovery, and one skill per plugin invocable.

## Context
- The last live Codex check ran 2026-12-02 on Codex CLI 0.166.0 (`docs/references/plugin-compatibility.md`, T-0901, T-0903, T-0904). Since then the 1.0.55 trim made 18 skills user-only in both hosts through `agents/openai.yaml` (`allow_implicit_invocation: false`), and code-projects joined. None of that has been seen in a live Codex session.
- The T-0901 method: a throwaway git project outside the repo, `codex plugin marketplace add <checkout>`, `codex plugin add <plugin>@nonoun-work`, app-server `skills/list` and `hooks/list`, `codex exec --json -s read-only` probes, then undo with `~/.codex/config.toml` byte-identical to a saved copy.
- Run after T-1085 lands so the design result is the fixed one.

## Do
- Install all seven plugins in a throwaway project with Codex 0.166.0 or newer, list skills and hooks, invoke one visible skill per plugin with `codex exec -s read-only`, and confirm the 19 user-only skills are absent from implicit discovery.
- Undo every config change and record the evidence as a dated section in `docs/references/plugin-compatibility.md`; logs stay under the ticket's records dir.

## Acceptance criteria
- The new dated section in `docs/references/plugin-compatibility.md` marks each claim [V] with its log file, or [U].
- `~/.codex/config.toml` is byte-identical to its pre-run copy (`cmp` exits 0, recorded in the undo log).
- `python3 plugins/sdlc/scripts/docs_check.py --root .` reports 0 errors.

## Outcome

2026-12-18 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: d707b3195e70
- Changed: see commits
- Commits: b097e08 T-1087: live Codex check of the trimmed listing; 75aae9e T-1087: record lane T-1087-t1087
- Check: 1 The new dated section in `docs/references/plugin-compatibility.md` marks each claim [V] with its ...: pass
- Check: 2 `~/.codex/config.toml` is byte-identical to its pre-run copy (`cmp` exits 0, recorded in the undo...: pass
- Check: 3 `python3 plugins/sdlc/scripts/docs_check.py --root .` reports 0 errors: pass
- Follow-up: note: redck.py deviations printed no process deviation: lines, and the... -> notes.md
- Follow-up: note: the logs the new section cites are git-ignored and live in the main... -> notes.md
- Follow-up: note: plugin-compatibility.md:35 says the project was "under the... -> notes.md
