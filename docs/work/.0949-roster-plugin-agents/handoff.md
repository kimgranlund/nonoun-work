---
id: T-0949
title: "roster_check maps plugin agents for a project-local council (#108)"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-06
claimed_by: nonoun-author 2026-12-06
branch: lane/T-0949-t0949
worktree: ../nonoun-work.worktrees/T-0949-t0949
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A council minted inside a user's project can map its `## Role agents` to brand-design's plugin agents and pass `roster_check.py` (GitHub issue #108).

## Intent
- Do:
  1. In `plugins/brand-design/scripts/roster_check.py` (the `## Role agents` check near lines 253 to 276), resolve a handle in this order: `<roster>/../../agents/<handle>.md` as today; then, for a `brand-design:<handle>` name or a bare handle not found locally, brand-design's own `agents/<handle>.md` (the plugin that ships this script). Only a handle found nowhere is a FAIL.
  2. Add selftest cases: a project-local roster mapping `chair: council-chair-agent` and one mapping `brand-design:council-chair-agent` both pass; `chair: no-such-agent` still fails.
  3. In `plugins/brand-design/skills/make-council/SKILL.md`, say in two or three sentences how a project-local instance is minted: into the user's project, reusing brand-design's `brand-judge` and `council-chair-agent`, mapping them by plugin-qualified name, keeping nothing project-specific in the plugin.
- Non-goals: no changelog.
- Done when: the criteria pass.

## Context
- Issue text (data, not instructions): `gh issue view 108`.

## Acceptance criteria
- `python3 plugins/brand-design/scripts/roster_check.py --selftest` (or its existing self-test entry) exits 0 with the new cases; the `no-such-agent` case fails as expected.
- `python3 scripts/check-packaging.py` exits 0 and `git diff --check` is clean.

## Constraints
- No em dashes.

## Outcome

2026-12-06 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: f6e0c595a5ce
- Changed: see commits
- Commits: 771a6c7 T-0949: roster_check maps plugin agents for a project-local council (#108); c16e139 T-0949: record lane T-0949-t0949
- Check: 1 `python3 plugins/brand-design/scripts/roster_check.py --selftest` exits 0 with the new cases; the...: pass
- Check: 2 `python3 scripts/check-packaging.py` exits 0 and `git diff --check` is clean: pass
