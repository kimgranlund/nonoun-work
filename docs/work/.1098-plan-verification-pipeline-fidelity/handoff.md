---
id: T-1098
issue: 273
title: "plan-verification: trace fidelity through a pipeline"
type: feature        # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1098-t1098
worktree: ../nonoun-work.worktrees/T-1098-t1098
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`plan-verification` has a worked outcome rubric that follows one synthetic item through a transformation pipeline, so a preview match cannot stand in for a lost property such as editability (#260).

## Context
- Source: issue #260 (P1).
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view <n>`. Its acceptance checks state the intent; the criteria below are what this ticket must show.
- Put each worked example in a `references/` file of the skill and add one pointer line to SKILL.md, so the skill body and the sdlc skill listing stay inside their caps (`scripts/check-packaging.py`). These skills are preloaded into roles: keep the pointer short.
- Examples are synthetic and project-neutral. Name no real product, person or private project.
- Read `plugins/sdlc/AGENTS.md` (Checks) before editing.
- Target: `plugins/sdlc/skills/plan-verification/references/` and a pointer in its SKILL.md.

## Do
- Add the rubric: properties per boundary (content, geometry, appearance, structure, editability) with tolerances and allowed degradation; one serialized artifact reused for preview and import with a stable item id; pipeline stages apart from parallel consumers.
- Show both failures (extraction drops the outline; only the final consumer flattens it) with the first differing boundary for each, and an outcome check that edits or resizes the final object.

## Acceptance criteria
- `plugins/sdlc/skills/plan-verification/SKILL.md` links the rubric, and it names both failures with their first differing boundary and the edit-or-resize outcome check.
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` passes.
- `python3 plugins/sdlc/scripts/prompt_lint.py` and `python3 scripts/check-packaging.py` pass.

## Outcome

2026-12-18 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 442e1028ad8c
- Changed: see commits
- Commits: 30d8ff4 T-1098: plan-verification traces fidelity through one pipeline; 77f2f46 T-1098: record lane T-1098-t1098
- Check: 1 SKILL.md links the rubric and names both failures with first differing boundary and the edit-or-r...: pass
- Check: 2 `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA`: pass
- Check: 3 `python3 plugins/sdlc/scripts/prompt_lint.py` and `python3 scripts/check-packaging.py`: pass
- Follow-up: note: pipeline-fidelity.md:8 names badge-01 as shared with the... -> notes.md
- Follow-up: note: pipeline-fidelity.md ends with "tracked separately" for minimum... -> notes.md
- Follow-up: decide: plan gate 1 rubric under references/ with a short SKILL.md route... -> notes.md
- Follow-up: decide: plan gate 2 trace source, extraction, encoding; identical bytes to... -> notes.md
- Follow-up: decide: plan gate 3 drop the outline in extraction, then restore it and... -> notes.md
- Follow-up: decide: plan gate 4 show the two defects implicate different stages; a... -> notes.md
- Follow-up: decide: plan gate 5 command block: met -> notes.md
