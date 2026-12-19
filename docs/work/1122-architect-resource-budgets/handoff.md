---
id: T-1122
issue: 320
title: "architect: resource budgets in interchange contracts"
type: feature        # feature | bug | chore | spike | idea
status: claimed       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1097, T-1121]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1122-t1122
worktree: ../nonoun-work.worktrees/T-1122-t1122
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`architect` makes resource budgets explicit in interchange contracts: units, per-item and aggregate limits, the enforcing stage, and unique-resource versus per-use cost (#313).

## Context
- Source: issue #313 (P1). Extends T-1097's compatibility guidance (#272); runs after it.
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view <n>`. Its acceptance checks state the intent; the criteria below are what this ticket must show.
- Examples and fixtures are synthetic. Name no real product, person or private project. A skill in another plugin is named, never linked.
- Read `plugins/sdlc/AGENTS.md` (Checks). Put the worked example in a `references/` file with one short pointer in SKILL.md; these skills are preloaded into roles.

## Do
- Add the resource accounting example to architect's compatibility reference, with negative controls in `checks-that-bite`: UTF-8 at the byte limit and one byte over with multibyte text, rejected before parsing or decoding; root nodes, descendants and depth counted one way; vectors valid alone but over a cumulative geometry budget; a shared asset decoded once while each placement counts; a distinct-asset case over the decoded pixel limit; the same fixtures at producer and consumer, rejected before host mutation with an actionable diagnostic.

## Acceptance criteria
- architect's reference holds the example with all four checks from the issue, and checks-that-bite links its controls.
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA`, `python3 plugins/sdlc/scripts/prompt_lint.py` and `python3 scripts/check-packaging.py` pass.
