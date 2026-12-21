---
id: T-1248
issue: 588
title: "brand-design: the project stamp replaces three kinds of file without checking who wrote them"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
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

## Outcome

2026-12-21 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: d60bc64cb0b8
- Changed: see commits
- Commits: 0557b1e T-1248: brand-design: the project stamp replaces three kinds of file without checking who wrote them; 0d1ef0a T-1248: record lane T-1248-t1248
- Check: 1 Each of the three, when present and not written by a stamp or edited since, stops the stamp befor...: pass
- Check: 2 A second stamp over an unedited first one still succeeds, in linked and snapshot form, after a co...: pass
- Check: 3 A stamp made by an earlier release version of the server file is still recognised as ours: pass
- Check: 4 The brand-design selftests and `git diff --check` pass, and CHANGELOG Unreleased names the change: pass
- Follow-up: fix-now: plugins/brand-design/skills/brand-corpus/references/stamping.md:72... -> notes.md
- Follow-up: decide: plugins/brand-design/scripts/brand_stamp.py:726 refuses every... -> notes.md
- Follow-up: note: plugins/brand-design/scripts/brand_stamp.py:330 accepts a record... -> notes.md
