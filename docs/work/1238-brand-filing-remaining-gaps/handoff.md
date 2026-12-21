---
id: T-1238
issue: 573
title: "brand-design: a project stamp can still overwrite a handwritten skill or agent"
type: bug             # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1238-t1238
worktree: ../nonoun-work.worktrees/T-1238-t1238
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Filing never replaces a file it did not write, and a stop is an error a script can see.

## Context
Left open by T-1224 and T-1225. A project stamp still overwrites a handwritten `.claude/skills/ask-brand/SKILL.md` or `.claude/agents/brand-liaison.md`. `corpus_migrate.py` prints STOP for a root that mixes old and new layouts but exits 0. `mark_alpha.py` never reads `display` or `visibility`, so a hidden shape can count toward a solid mark (read in the code, not run). `guidelines_ledger.py` still turns non-text `brand`, `created`, deferral and `move` values into text.

## Acceptance criteria
- [ ] A project stamp over a handwritten skill or agent is refused with both files unchanged; a second stamp over its own output still works. The base overwrites them.
- [ ] A mixed root exits nonzero with the same STOP line.
- [ ] A mark whose only fill has `display:none` or `visibility:hidden` does not pass as solid. Show the base result first.
- [ ] Each named ledger field rejects null, number, list and object.
- [ ] Every changed script's selftest holds the cases and a control.

## Constraints
Local checks only.
