---
id: T-1121
issue: 319
title: "plan-verification: minimum useful outcomes for imports and batches"
type: feature        # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1098, T-1096]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1121-t1121
worktree: ../nonoun-work.worktrees/T-1121-t1121
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`plan-verification` defines a minimum useful outcome for imports, conversions and batch operations, so an empty result that raised no error cannot pass (#312).

## Context
- Source: issue #312 (P1). Builds on T-1098 (pipeline fidelity, #273) and T-1096 (rollback examples, #271); runs after both.
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view <n>`. Its acceptance checks state the intent; the criteria below are what this ticket must show.
- Examples and fixtures are synthetic. Name no real product, person or private project. A skill in another plugin is named, never linked.
- Read `plugins/sdlc/AGENTS.md` (Checks). Put the worked example in a `references/` file with one short pointer in SKILL.md; these skills are preloaded into roles.

## Do
- Add the rubric: complete, useful partial, unintentionally empty, recoverable failure, terminal failure, with what counts as useful for the example. Paired fixtures for intentional transparency (valid) and total loss through omissions (stops before committing, offers a fallback); a useful partial and a background-only result; a recheck after the final selection where deselecting the last usable part invalidates success; stable diagnostic codes with plain guidance, a reworded message keeping its class, unknown warnings kept, and a successful API call that alone cannot pass.
- Add the matching negative controls to `checks-that-bite`'s reference, and name `app-as-cli` (dev-tools) for exposing the outcome to callers.

## Acceptance criteria
- plan-verification's SKILL.md links the rubric with all five classes and the paired fixtures; checks-that-bite links the negative controls.
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA`, `python3 plugins/sdlc/scripts/prompt_lint.py` and `python3 scripts/check-packaging.py` pass.

## Outcome

2026-12-18 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 56964620c401
- Changed: see commits
- Commits: 9097e20 T-1121: plan-verification minimum useful outcome; checks-that-bite empty-success controls and verdict lines; 138ffeb T-1121: record lane T-1121-t1121
- Check: 1 plan-verification's SKILL.md links the rubric with all five classes and the paired fixtures; chec...: pass
- Check: 2 `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA`, `python3 plugins/sdlc/scripts/prom...: pass
- Follow-up: note: plugins/sdlc/skills/checks-that-bite/references/harness-effects.md:... -> notes.md
- Follow-up: note: the red-checkpoint script printed no process deviation: lines, and... -> notes.md
- Follow-up: note: plan gate 1 worked reference plus short SKILL.md pointer, table... -> notes.md
- Follow-up: note: plan gate 2 all five classes, editable result, useful partial with... -> notes.md
- Follow-up: note: plan gate 3 recompute on final selection, batch per-item plus... -> notes.md
- Follow-up: note: plan gate 4 stable codes, reword keeps class, unknown warning kept... -> notes.md
- Follow-up: note: plan gate 5 reuse #273/#271 fixture and item id, resources left to... -> notes.md
- Follow-up: note: plan verify walk table twice, old verdict fails after last useful... -> notes.md
- Follow-up: note: plan commands check.sh --changed, prompt_lint, check-packaging, git... -> notes.md
- Follow-up: note: plan build report with reproduction steps and failing control... -> notes.md
