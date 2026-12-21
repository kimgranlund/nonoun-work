---
id: T-1235
issue: 570
title: "bug: sdlc: the release digest reports negative job seconds for a CI run in progress"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1235-t1235
worktree: ../nonoun-work.worktrees/T-1235-t1235
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`digest.py collect` reports an unfinished CI job as unknown, never as a number.

## Context
Seen 2026-12-20, collecting while run 50713285599 (`v1.0.73`) was in progress: `ci.finished_at` was `0001-01-01T00:00:00Z` and the job's `seconds` was -63933416279. `gh run view --json jobs` gives an unfinished job a zero `completedAt`, and `plugins/sdlc/scripts/digest.py` (`jobs.append`, near line 175) parses it as a real time. Its `unknown[]` list then never names the field.

## Acceptance criteria
- [ ] With a stubbed `gh` whose job has `completedAt` `0001-01-01T00:00:00Z`, `finished_at` and the job's `seconds` are null and both are named in `unknown[]`. The base reports the negative number.
- [ ] A finished run keeps its times, and `python3 plugins/sdlc/scripts/digest.py selftest` passes.
- [ ] `python3 plugins/sdlc/scripts/check.py` and `git diff --check` pass, and CHANGELOG Unreleased names the change.

## Constraints
Local checks only, with a stubbed `gh`.

## Outcome

2026-12-20 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: e39706aeb15a
- Changed: see commits
- Commits: a3275b9 T-1235: the release digest reports an unfinished CI job as unknown (#570); c4cbb2b T-1235: record lane T-1235-t1235
- Check: 1 Stubbed gh with a zero `completedAt` gives null `finished_at` and job `seconds`, both named in `u...: pass
- Check: 2 A finished run keeps its times and the selftest passes: pass
- Check: 3 `check.py` and `git diff --check` pass, and CHANGELOG Unreleased names the change: pass
- Follow-up: decide: plugins/sdlc/scripts/fixtures/digest.schema.json and its identical... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/digest.py:180 finished_at is null when any job... -> notes.md
