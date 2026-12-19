---
id: T-1110
issue: 301
title: "flaky-gates: mutating checks and causes beyond contention"
type: feature        # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1110-t1110
worktree: ../nonoun-work.worktrees/T-1110-t1110
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`flaky-gates` catches a check that repairs stale artifacts before it reports, and no longer reads fail-under-load plus pass-in-isolation as proof of contention (#290, #294).

## Context
- Sources: issues #290 (P0) and #294 (P1).
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view <n>`. Its acceptance checks state the intent; the criteria below are what this ticket must show.
- Read `plugins/dev-tools/AGENTS.md` before editing. Keep each `SKILL.md` under its size limit by moving sections to `references/`.
- Examples and fixtures are synthetic. Name no real product, person or private project.
- Target: `plugins/dev-tools/skills/flaky-gates/SKILL.md` (section 3 decision rules) and a new `references/` file for the fixtures.

## Do
- #290: inspect the initial state before generators, snapshot updates, auto-fixes or install hooks; a fixture with one stale tracked output, its pre-run digest and exit code; both command orders; tracked and relevant ignored outputs watched for change, user edits preserved; the checkout verdict reported apart from the regenerated one, with a clean control.
- #294: the load-plus-isolation pair becomes a reason to investigate; two fixtures with the same pattern (shared mutable output, resource pressure); concurrency fixed while resources are isolated, then load varied; what to inspect before changing timeouts; an inconclusive comparison reports uncertainty and the next discriminating check; a regression control that fails on a quiet host.
- If the fixtures are scripts, add them under `scripts/` with a test that runs them.

## Acceptance criteria
- SKILL.md section 3 no longer calls the pair proof of contention, and links the new reference.
- The reference holds both #290 command orders and both #294 fixtures, each with its control; any fixture script runs from its stated command.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.

## Outcome

2026-12-18 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 13cb6c6541aa
- Changed: see commits
- Commits: 3640024 T-1110: leg B shared-writer cell matches same_pattern.py (verifier fix-now); ac00bcf T-1110: flaky-gates diagnoses mutating checks and causes before blaming load; db8b5d7 T-1110: record lane T-1110-t1110
- Check: 1 SKILL.md section 3 no longer calls the pair proof of contention, and links the new reference: pass
- Check: 2 The reference holds both #290 command orders and both #294 fixtures, each with its control; any f...: pass
- Check: 3 `python3 scripts/check-packaging.py` and `git diff --check` pass: pass
- Follow-up: fix-now: plugins/dev-tools/skills/flaky-gates/references/diagnose-before-bla... -> notes.md
- Follow-up: note: the load in the fixtures is simulated by slot counts and barriers... -> notes.md
- Follow-up: note: plan gate 1 replace the automatic contention verdict in section 3... -> notes.md
- Follow-up: note: plan gate 2 #290 from the #270 synthetic release example, two... -> notes.md
- Follow-up: note: plan gate 3 #294 shared-output and resource-pressure failures... -> notes.md
- Follow-up: note: plan gate 4 checking first exposes drift, building first masks it... -> notes.md
- Follow-up: note: plan gate 5 run python3 scripts/check-packaging.py and git diff... -> notes.md
- Follow-up: note: plan gate 6 record the command, failing control, passing result and... -> notes.md
