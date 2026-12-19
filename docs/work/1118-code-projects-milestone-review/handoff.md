---
id: T-1118
issue: 316
title: "code-projects: optional milestone review of project lessons"
type: feature        # feature | bug | chore | spike | idea
status: claimed       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1117]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1118-t1118
worktree: ../nonoun-work.worktrees/T-1118-t1118
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`code-projects` offers an optional milestone review that sorts project lessons into local facts, duplicates of known issues and proposals for reusable tools (#309).

## Context
- Source: issue #309 (P1).
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view <n>`. Its acceptance checks state the intent; the criteria below are what this ticket must show.
- Examples and fixtures are synthetic. Name no real product, person or private project. A skill in another plugin is named, never linked.
- Read `plugins/code-projects/AGENTS.md`. The review must work without the dev-tools or context plugins installed; name `skill-report-card` and `closed-loop-run`, never link them.

## Do
- Add the review to the end-of-thread or milestone guidance: a compact record (observation, evidence, mechanism, limits, owner, existing coverage, proposed change, a check that could fail); three worked examples (a local preference kept, a duplicate linked to an existing issue, a new proposal with a synthetic reproduction).
- Read-only by default; strip private names, payloads, paths and identifying details before sharing; publish only within the user's authorization. Track source proposals apart from consolidated tickets, and filed, implemented and verified apart.

## Acceptance criteria
- The relevant code-projects skill links the review, and it holds the record shape, the three examples and the privacy and authorization rules.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.
