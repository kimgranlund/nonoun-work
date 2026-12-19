---
id: T-1121
issue: 319
title: "plan-verification: minimum useful outcomes for imports and batches"
type: feature        # feature | bug | chore | spike | idea
status: claimed       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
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
