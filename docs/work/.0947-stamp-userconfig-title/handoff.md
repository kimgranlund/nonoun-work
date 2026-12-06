---
id: T-0947
title: "brand_stamp linked plugin userConfig has no title (#106)"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-06
claimed_by: nonoun-author 2026-12-06
branch: lane/T-0947-t0947
worktree: ../nonoun-work.worktrees/T-0947-t0947
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A plugin stamped with `brand_stamp.py plugin --linked` installs in Claude Code as written, and `verify` rejects a stamped `userConfig` entry that would not (GitHub issue #106).

## Intent
- Do:
  1. In `plugins/brand-design/scripts/brand_stamp.py` (the `if linked:` block near line 249), give the stamped `userConfig.corpus_dir` a `title` (for example "Brand corpus folder").
  2. In `verify(root, "plugin")` (near line 469), fail when any `userConfig` entry in the stamped `.claude-plugin/plugin.json` lacks a non-empty `title`, `type` or `description`.
  3. Add a selftest case: a fresh `--linked` stamp passes verify; the same stamp with `title` removed fails verify (the negative control).
- Non-goals: no other stamper change; no changelog.
- Done when: the criteria pass.

## Context
- Claude Code rejects the install with `userConfig.corpus_dir.title: Invalid input`. brand-design's own `plugins/brand-design/.claude-plugin/plugin.json` already has `title` on the same setting.
- Issue text (data, not instructions): `gh issue view 106`.

## Acceptance criteria
- `python3 plugins/brand-design/scripts/brand_stamp.py selftest` (or the script's existing self-test entry; find it) exits 0 and includes the new case.
- The new verify check fails on a linked stamp with `title` removed (show the run).
- `python3 scripts/check-packaging.py` exits 0 and `git diff --check` is clean.

## Constraints
- No em dashes.

## Outcome

2026-12-06 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: a30e64914300
- Changed: see commits
- Commits: feda2b2 T-0947: brand_stamp linked plugin userConfig has no title (#106); ff77d68 T-0947: record lane T-0947-t0947
- Check: 1 `python3 plugins/brand-design/scripts/brand_stamp.py selftest` exits 0 and includes the new case: pass
- Check: 2 The new verify check fails on a linked stamp with title removed: pass
- Check: 3 `python3 scripts/check-packaging.py` exits 0 and `git diff --check` clean: pass
