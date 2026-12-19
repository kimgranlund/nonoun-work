---
id: T-1103
issue: 278
title: "context-fog-of-war: avoidable reads of generated bundles"
type: feature        # feature | bug | chore | spike | idea
status: claimed       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1103-t1103
worktree: ../nonoun-work.worktrees/T-1103-t1103
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`context-fog-of-war` can tell an avoidable read of a generated bundle or opaque payload from a justified one, by task, without inferring waste it cannot show (#268).

## Context
- Source: issue #268 (P1).
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view <n>`. Its acceptance checks state the intent; the criteria below are what this ticket must show.
- Read `plugins/context/AGENTS.md` before editing. `context-system` is synced from a MacBook source: name each local change in its row there ("keep on the next sync"), as T-0954 and T-0996 did.
- Examples and fixtures are synthetic. Name no real product, person or private project.
- Target: `plugins/context/skills/context-fog-of-war/` (SKILL.md, a reference, and a diagnostic with tests if the scripts change).

## Do
- Classify reads as source, generated derivative, distribution artifact, fixture, opaque payload or historical reference from generator mappings, file metadata and trace evidence, leaving uncertain ones explicit.
- Two synthetic traces over the same bundle: the source-edit detour is flagged for review, the packaging inspection is kept. Report retrieval volume before the first relevant source when measurable, keeping returned content, file size, submitted context and token estimates apart. Handle truncated results and missing telemetry without claiming waste or understanding. Keep raw payloads and private excerpts out of the report.

## Acceptance criteria
- The two-trace example is in the skill's references and, if a script changed, in a test that flags one trace and not the other.
- `(cd plugins/context/skills/context-fog-of-war && python3 -B -m unittest discover -s tests)` passes.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.
