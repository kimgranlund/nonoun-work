---
id: T-1124
issue: 323
title: "fill-worksheet: hold answers for revised fields"
type: bug             # feature | bug | chore | spike | idea
status: claimed       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1124-t1124
worktree: ../nonoun-work.worktrees/T-1124-t1124
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`fill-worksheet` stops restoring a saved answer into a field whose label or meaning changed under the same worksheet id (found by the T-1116 audit).

## Context
- Source: the T-1116 fill-worksheet audit (#307 follow-up). Drafts are keyed by worksheet id and round, which already keeps different worksheets apart, but there is no per-field revision, so a revised field label under the same worksheet id gets the old answer.
- Read `plugins/design/AGENTS.md` (Checks). The browser checks need Playwright in a scratch project.
- Examples and fixtures are synthetic.

## Do
- Give each field a revision (an explicit attribute, else a hash of its label and options) saved with its answer; hold an answer whose field revision changed instead of restoring it, and show how to recover or discard it, as explore-variants does since T-1116.
- Add a browser case with a negative control.

## Acceptance criteria
- With the fix reverted the new revised-field case fails; with it the fill-worksheet browser check passes (commands and output in the result).
- SKILL.md documents the field revision and the held-answer rule.
- `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` passes.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.
