---
id: T-1118
issue: 316
title: "code-projects: optional milestone review of project lessons"
type: feature        # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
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

## Outcome

2026-12-18 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: ecc399957b67
- Changed: see commits
- Commits: 8c4c0e6 T-1118: code-projects optional milestone review in the memory skill; d43fe5c T-1118: record lane T-1118-t1118
- Check: 1 The relevant code-projects skill links the review, and it holds the record shape, the three examp...: pass
- Check: 2 `python3 scripts/check-packaging.py` and `git diff --check` pass: pass
- Follow-up: note: plugins/code-projects/skills/memory/references/milestone-review.md... -> notes.md
- Follow-up: note: plan gate Build 1 evidence first, eight-field record... -> notes.md
- Follow-up: note: plan gate Build 2 three synthetic cases, unknown coverage recorded... -> notes.md
- Follow-up: note: plan gate Build 3 privacy before drafting, shareable text reviewed... -> notes.md
- Follow-up: note: plan gate Build 4 two source proposals to one ticket with separate... -> notes.md
- Follow-up: note: plan gate Verify walk-through with memory off and optional plugins... -> notes.md
- Follow-up: note: plan gate on the two repository checks check-packaging.py, git diff... -> notes.md
- Follow-up: note: plan instruction to follow #302's recording policy: not checked -> notes.md
