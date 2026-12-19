---
id: T-1123
issue: 322
title: "context-system: refresh generated index inventories"
type: feature        # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1123-t1123
worktree: ../nonoun-work.worktrees/T-1123-t1123
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`context-system` can regenerate a generated index inventory and detect a stale one while leaving authored text byte for byte unchanged (#266, the part T-1102 left open).

## Context
- Source: issue #266 and the coordination note on #277. T-1102 landed the lean profile, the authored and generated index roles and `fixtures/lean-repo`, but the skill has no inventory generator or refresh command, so #266's refresh check and both #277 note checks were not met.
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view 266`, and `gh issue view 277 --comments` for the note.
- Read `plugins/context/AGENTS.md`. A local change to a synced skill is named in its row there ("keep it on the next sync").
- Examples and fixtures are synthetic.

## Do
- Add a small standard-library command (or a mode of an existing script) that rewrites only the generated block of an index file from its declared source set and reports a stale block without writing (`--check`).
- Use `fixtures/lean-repo`: add a source file in a scratch copy, show the freshness check failing, run refresh, then compare the authored text byte for byte and confirm the new entry.
- Name the command in SKILL.md's Tools table.

## Acceptance criteria
- A test adds a source file to a copy of `fixtures/lean-repo`, the freshness check exits non-zero, refresh makes it pass, and the authored text outside the generated block is byte-identical before and after.
- `(cd plugins/context/skills/context-system && python3 -B -m unittest discover -s tests)` passes.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.

## Outcome

2026-12-18 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 4be3b1994e10
- Changed: see commits
- Commits: 9759103 T-1123: context-system refreshes generated index inventories; ff52902 T-1123: record lane T-1123-t1123
- Check: 1 A test adds a source file to a copy of fixtures/lean-repo, the check exits non-zero, refresh make...: pass
- Check: 2 `(cd plugins/context/skills/context-system && python3 -B -m unittest discover -s tests)` passes: pass
- Check: 3 `python3 scripts/check-packaging.py` and `git diff --check` pass: pass
- Follow-up: note: plugins/context/skills/context-system/tests/test_lean_profile.py:80... -> notes.md
- Follow-up: note: plan gate 1 stdlib, Python 3.9+, glob relative to index dir, files... -> notes.md
- Follow-up: note: plan gate 2 delimiters in both fixture indexes, authored text... -> notes.md
- Follow-up: note: plan gate 3 replace only between delimiters, keep line endings and... -> notes.md
- Follow-up: note: plan gate 4 document in SKILL.md Tools table, entry-files.md index... -> notes.md
- Follow-up: note: plan gate 5 verify list: stale, unchanged snapshot, one sorted new... -> notes.md
- Follow-up: note: plan gate 6 root-run captured check, refresh and recheck with exit... -> notes.md
- Follow-up: note: #277 note check 1 add a source file, freshness check fails and... -> notes.md
- Follow-up: note: #266 refresh check preserve authored explanations, detect... -> notes.md
- Follow-up: note: profile.json re-hash: only two sha256 values moved, SKILL.md entry... -> notes.md
