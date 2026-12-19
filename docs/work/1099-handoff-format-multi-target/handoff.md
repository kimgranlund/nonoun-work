---
id: T-1099
issue: 274
title: "handoff-format: multi-target release maintenance example"
type: feature        # feature | bug | chore | spike | idea
status: claimed       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1099-t1099
worktree: ../nonoun-work.worktrees/T-1099-t1099
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`handoff-format` shows, as a conditional example, how a handoff for a project with generated files, several build targets or separate installers points to the durable instructions for each target (#263).

## Context
- Source: issue #263 (P2).
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view <n>`. Its acceptance checks state the intent; the criteria below are what this ticket must show.
- Put each worked example in a `references/` file of the skill and add one pointer line to SKILL.md, so the skill body and the sdlc skill listing stay inside their caps (`scripts/check-packaging.py`). These skills are preloaded into roles: keep the pointer short.
- Examples are synthetic and project-neutral. Name no real product, person or private project.
- Read `plugins/sdlc/AGENTS.md` (Checks) before editing.
- Target: `plugins/sdlc/skills/handoff-format/references/` and a pointer in its SKILL.md. Add no mandatory file or section to the handoff format.

## Do
- Add a compact handoff that maps each target to its source of truth, generated outputs, freshness check, packaging command and install entry point, with a linked synthetic regression fixture and the checks that need a native host or manual review.
- Add the small single-target counterpart that only links the README.

## Acceptance criteria
- `plugins/sdlc/skills/handoff-format/SKILL.md` links the example, marked conditional, and the example holds both the multi-target and the single-target cases.
- `python3 plugins/sdlc/scripts/steps.py selftest` passes (the handoff format is unchanged).
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` passes.
- `python3 plugins/sdlc/scripts/prompt_lint.py` and `python3 scripts/check-packaging.py` pass.
