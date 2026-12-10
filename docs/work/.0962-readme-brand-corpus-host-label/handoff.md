---
id: T-0962
title: "Root README stops calling the brand-corpus MCP Claude Code only"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0962-t0962
worktree: ../nonoun-work.worktrees/T-0962-t0962
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
The root README describes where the brand-corpus MCP works as the brand-design docs do.

## Intent
- Do:
- First confirm each item still holds on current main (it was found by the T-0957 triage on 2026-12-10). Drop an item that no longer holds and name the command that showed it; if none holds, report `already-fixed`.
  1. `README.md:11` labels the brand-corpus MCP "(Claude Code only)". Check `plugins/brand-design/skills/brand-corpus/references/mcp-wiring.md` and both brand-design manifests for what Codex supports (Codex needs `corpus_dir`, discovery there is unverified), and make the README line say that in a few words.
- Non-goals: no change to brand-design files; no changelog.
- Done when: the criteria pass.

## Context
- Found by the T-0957 NOTES.md triage; the item text is in `docs/work/NOTES.md` under its source ticket heading. `plugins/sdlc/AGENTS.md` holds the sdlc rules and checks.
- Related closed tickets: T-0903 (brand-corpus MCP made to start under Codex; its fix-now follow-up named README.md:11), T-0948 (corpus discovery, Codex still needs corpus_dir). Read their Outcome before changing the code they touched.

## Acceptance criteria
- `grep -n 'Claude Code only' README.md` prints nothing, or the report shows the label is correct with the doc line that says so.
- `python3 scripts/check-packaging.py` exits 0; `git diff --check` is clean.

## Constraints
- No em dashes.

## Outcome

2026-12-10 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 6128e8eea587
- Changed: see commits
- Commits: 838e7f3 T-0962: root README says the brand-corpus MCP runs under Claude Code and Codex; e19c671 T-0962: record lane T-0962-t0962
- Check: 1 `grep -n 'Claude Code only' README.md` prints nothing, or the report shows the label is correct w...: pass
- Check: 2 `python3 scripts/check-packaging.py` exits 0; `git diff --check` is clean: pass
- Follow-up: note: README.md:11 says "Codex needs BRAND_CORPUS_DIR" where the handoff... -> notes.md
