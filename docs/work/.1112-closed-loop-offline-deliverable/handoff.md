---
id: T-1112
issue: 303
title: "closed-loop-run: portable offline deliverable example"
type: feature        # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1112-t1112
worktree: ../nonoun-work.worktrees/T-1112-t1112
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`closed-loop-run`'s verification ladder has a worked example for a deliverable meant to run offline after it is moved (#293).

## Context
- Source: issue #293 (P1).
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view <n>`. Its acceptance checks state the intent; the criteria below are what this ticket must show.
- Read `plugins/dev-tools/AGENTS.md` before editing. Keep each `SKILL.md` under its size limit by moving sections to `references/`.
- Examples and fixtures are synthetic. Name no real product, person or private project.
- Target: `plugins/dev-tools/skills/closed-loop-run/references/verification-ladder.md`.

## Do
- Add the example: local reference checks first; only the declared deliverables copied to an unrelated temp folder; a fresh browser context with network off; the file entry point opened; links, fragments, embedded views, styles and scripts checked; reads of the original checkout or a dev server detected; one representative interaction with its download inspected; narrow and dark-viewer conditions where they apply.
- Show a missing asset and an absolute source path that pass in development and fail after relocation, each with the ladder level that caught it and the host checks still outstanding.

## Acceptance criteria
- verification-ladder.md holds the example with both failure cases and their catching level.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.

## Outcome

2026-12-18 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 021bc44961bf
- Changed: see commits
- Commits: 18d846b T-1112: closed-loop-run worked offline deliverable example; 78d64f8 T-1112: record lane T-1112-t1112
- Check: 1 verification-ladder.md holds the example with both failure cases and their catching level: pass
- Check: 2 `python3 scripts/check-packaging.py` and `git diff --check` pass: pass
- Follow-up: note: Plan gate 1 V0/V1/V2 identity, hashes, local refs, fragments... -> notes.md
- Follow-up: note: Plan gate 2 V3: declared files only to an unrelated temp folder... -> notes.md
- Follow-up: note: Plan gate 3 V4 links, fragments, embedded views, styles and scripts... -> notes.md
- Follow-up: note: Plan gate 4 two independent faults, first catching level, why... -> notes.md
- Follow-up: note: Plan gate 5 compact table of expected and observed by level... -> notes.md
- Follow-up: note: Plan gate 6 label illustrative traces explicitly: partly met -> notes.md
- Follow-up: note: Plan gate 7 offline claims only for the browser and artifact... -> notes.md
- Follow-up: note: Plan gate 8 build report with reproduction steps, failing control... -> notes.md
