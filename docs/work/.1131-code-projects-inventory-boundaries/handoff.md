---
id: T-1131
issue: 331
title: "code-projects: validate only generated inventory rows"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: [T-1117, T-1123]  # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1131-t1131
worktree: ../nonoun-work.worktrees/T-1131-t1131
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
budget_usd: 30
---

## Goal
Make the standalone Code Projects checker agree with Context on which files belong to a generated inventory. Keep authored navigation links subject to route validation.

## Context
P1 follow-up to #315 and #322. Reproduced on both layouts at `6dcb1b3` with Python 3. In `plugins/code-projects/tests/check_context.py`, `check()` collects links from the entire document. Context's `refresh_inventory.py` owns only rows inside a marked block and lists only files. This can fail a valid CI check or hide a missing row.

## Repro
1. Copy `plugins/context/skills/context-system/fixtures/lean-repo` to a temporary directory called `$root`.
2. Run `python3 -B plugins/code-projects/tests/check_context.py "$root"` and confirm the baseline passes.
3. Append `See [design rules](CONTEXT.md).` after the end marker in `$root/design/INVENTORY.md`.
4. Run `python3 -B plugins/context/skills/context-system/scripts/refresh_inventory.py --check "$root/design/INVENTORY.md"`.
5. Run the Code Projects check again.
6. Restore the original inventory.
7. Move the first generated link, unchanged, to an authored sentence just before the begin marker. Keep the source file in place.
8. Repeat both checks.

## Expected
Both checks accept the valid authored link. Both detect the missing generated row.

## Actual
In the first case Context reports `fresh` and Code Projects reports `ERROR inventory-drift design/INVENTORY.md`. In the second Context reports `stale generated block` and Code Projects reports `PASS profile lean: 0 error(s)`.

## Constraints
Read `plugins/code-projects/AGENTS.md`. Preserve standalone checking, existing unmarked inventories and authored guidance. Keep refresh ownership in Context. Coordinate with #332, which changes profile resolution in the same checker.

## Acceptance criteria
- Automated cases cover both failures in both layouts and still identify a broken link outside the block by file and line.
- With the real generator, adding a matching file causes drift, refresh repairs it, and the second refresh changes no bytes. Authored content and the single stored fact survive both passes.
- `python3 -B -m unittest discover -s plugins/code-projects/tests -v` passes, including the standalone run without Context installed.
- `python3 scripts/check-packaging.py` and `git diff --check` pass. Record the failing control, corrected result and any unverified behavior in the build report.

## Outcome

2026-12-18 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 9a8be8a7997b
- Changed: see commits
- Commits: c052781 T-1131: code-projects validates only generated inventory rows; a978ae2 T-1131: record lane T-1131-t1131
- Check: 1 Automated cases cover both failures in both layouts and still identify a broken link outside the ...: pass
- Check: 2 Real generator: new file causes drift, refresh repairs, second refresh changes no bytes, authored...: pass
- Check: 3 `python3 -B -m unittest discover -s plugins/code-projects/tests -v` passes, including standalone ...: pass
- Check: 4 `python3 scripts/check-packaging.py` and `git diff --check` pass; failing control, corrected resu...: pass
- Follow-up: note: no builder report file builder-.md was present in the artifacts... -> notes.md
- Follow-up: note: plan gate step 1a -p test_context_profile.py passes both... -> notes.md
- Follow-up: note: plan gate step 1b directory matching the glob, unmarked... -> notes.md
- Follow-up: note: plan gate step 2a full discovery passes, packaging and diff --check... -> notes.md
- Follow-up: note: plan gate step 2b Context test_lean_profile.py passes; integration... -> notes.md
