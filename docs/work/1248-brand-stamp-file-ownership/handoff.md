---
id: T-1248
issue: 588
title: "brand-design: the project stamp replaces three kinds of file without checking who wrote them"
type: bug             # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1248-t1248
worktree: ../nonoun-work.worktrees/T-1248-t1248
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A project stamp never replaces a file that it did not write or that somebody edited since.

## Context
`emit_project` in `plugins/brand-design/scripts/brand_stamp.py` already refuses to replace a facts skill, ask skill or liaison agent that is not its own (`_is_stamped`), and refuses files in the snapshot folder that it would not write. It still replaces three without a look: `.claude/scripts/brand-corpus-mcp.py` (`_copy_mcp`), `.claude/PROVENANCE.json` (`_write_provenance`), and files in `.claude/corpus/` that carry a name the snapshot also writes (`_write_folder_corpus`).

## Acceptance criteria
- [ ] Each of the three, when present and not written by a stamp or edited since, stops the stamp before its first write, with the path named; each has a case that fails on the present code.
- [ ] A second stamp over an unedited first one still succeeds, in linked and snapshot form, after a corpus change too.
- [ ] A stamp made by an earlier release version of the server file is still recognised as ours.
- [ ] The brand-design selftests and `git diff --check` pass, and CHANGELOG Unreleased names the change.

## Constraints
Local checks only. brand-design and rsi never reference each other.
