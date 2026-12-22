---
id: T-1276
issue: 643
title: "sdlc: three small gaps the 1.0.84 checks noted"
type: chore           # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1276-t1276
worktree: ../nonoun-work.wt/T-1276-t1276
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
The gaps that the independent checks of T-1269 and T-1272 noted are closed before 1.0.84 ships.

## Context
Source: the Notes of the verifier reports of T-1269 and T-1272. None is wrong behaviour a user has met.

## Acceptance criteria
1. `plugins/sdlc/agents/verifier.md` and `plugins/sdlc/references/local-first.md` let a finished CI result stand in for a local full run only when the tree is clean at that commit; `check.py` holds the phrase, and cutting it fails.
2. `changelog.py`: a `write` that fails during `join` restores every file, with a case that fails when the error is swallowed; `add` refuses a changelog given as an absolute path outside the repository, with a case; `add` refuses, without a traceback, when the entry file's name is a folder, with a case.
3. `changelog.py selftest`, `check.py`, both role generators with `--check`, `python3 scripts/check-packaging.py` and `git diff --check` pass; a `changelog.d/` entry names the change.

## Constraints
- Files: `plugins/sdlc/agents/**`, `plugins/sdlc/adapters/codex/agents/**`, `plugins/sdlc/references/local-first.md`, `plugins/sdlc/scripts/check.py`, `plugins/sdlc/scripts/changelog.py`, `changelog.d/**`
