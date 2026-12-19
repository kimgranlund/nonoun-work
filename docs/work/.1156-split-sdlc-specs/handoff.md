---
id: T-1156
issue: 356
title: "docs: split docs/specs/sdlc into topic subfolders"
type: chore           # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1156-t1156
worktree: ../nonoun-work.worktrees/T-1156-t1156
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Split `docs/specs/sdlc/` into topic subfolders so it holds at most 12 documents directly, clearing the D-14 warning without breaking any link.

## Context
- `docs_check.py` warns: `D-14 docs/specs/sdlc/: 14 documents directly in this folder, over the cap of 12`.
- The folder holds `bounded-plan-correction.md`, `cascade-guard.md`, `cost-control.md`, `design.md`, `fleet-config.md`, `gate-lock-admission.md`, `lane-lifecycle.md`, `pillars.md`, `plan-doc-executor.md`, `plan-verification.md`, `restart-and-blocked-run-plan.md`, `solo-lane-assessment.md`, `solo-lane-contract.md`, `verifier-held-criteria.md`, plus `CONTEXT.md`, `INDEX.md`, `README.md`.
- 31 tracked files outside closed ticket records name `specs/sdlc/`; plugin files may link these specs too.
- Use `context:context-system`'s `check_move.py --before . --map <map.json>` before and `--after` the move, and keep `docs/CONTRIBUTING.md` rules for folder entry files.
- outcome metric: `python3 plugins/sdlc/scripts/docs_check.py` D-14 count, before: 1.

## Acceptance criteria
- `docs/specs/sdlc/` holds at most 12 documents directly; each new subfolder has the entry file the docs contract requires, and `INDEX.md` lists the new paths.
- Every link and written path to a moved file is updated: `check_move.py` before and after report no unresolved reference, and `python3 plugins/sdlc/scripts/docs_check.py` reports 0 errors, no D-14 and no new D-10.
- `python3 scripts/check-packaging.py` and `git diff --check` pass; closed ticket records under `docs/work/.*` are not rewritten.

## Outcome

2026-12-19 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 6aa7dea2de9c
- Changed: see commits
- Commits: 9c7786d T-1156: split docs/specs/sdlc with a solo-lane subfolder; af873f1 T-1156: record lane T-1156-t1156
- Check: 1 `docs/specs/sdlc/` holds at most 12 documents directly; each new subfolder has its entry file; `I...: pass
- Check: 2 Every link and written path to a moved file is updated; `check_move.py` before and after clean; `...: pass
- Check: 3 `check-packaging.py` and `git diff --check` pass; closed ticket records under `docs/work/.*` not ...: pass
- Follow-up: note: check_move.py --after did not bite on the evals evidence: path -> notes.md
- Follow-up: note: docs/specs/sdlc/solo-lane/solo-lane-assessment.md:2 still cites the... -> notes.md
