---
id: T-1229
issue: 564
title: "bug: sdlc: a verifier pass with indented evidence bullets is refused as unparsed"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1229-t1229
worktree: ../nonoun-work.worktrees/T-1229-t1229
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A verifier may put evidence in bullets indented under a criterion without the pass being refused.

## Context
`results.py` 294 `CRITERION_BULLET_RE` accepts leading whitespace, so a valid `- #1 a: pass. Evidence: ok` followed by `  - cmd: foo` makes the pass invalid (T-1187 verifier note, #522). The T-1187 builder found 56 of 655 past passes refused; nested evidence is one cause. T-1194's own verifier report has this shape.

## Acceptance criteria
- [ ] A pass whose parsed criterion is followed by indented bullets reads as `pass`. It reads as `invalid` on the base.
- [ ] A column-0 bullet that does not parse, an indented bullet with no parsed criterion above it, and an indented bullet that states a `fail` still make the pass `invalid`.
- [ ] The report counts how many of the past refused passes in `.sdlc/runtime/tasks` now read as a pass, and why the rest are refused.
- [ ] `python3 plugins/sdlc/scripts/check.py` and `git diff --check` pass, and CHANGELOG Unreleased names the change.

## Constraints
Local checks only, with fixtures in temporary folders. Never contact real GitHub.

## Outcome

2026-12-20 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: c950d472c177
- Changed: see commits
- Commits: ffba5b9 T-1229: an indented bullet that states a fail is never evidence (#564); 088105c T-1229: indented evidence under a parsed criterion is not a second verdict (#564); 8477dce T-1229: record lane T-1229-t1229
- Check: 1 a pass whose parsed criterion is followed by indented bullets reads as pass, invalid on the base: pass
- Check: 2 column-0 unparsed, orphan indented and indented fail bullets still make the pass invalid: pass
- Check: 3 the report counts the past refused passes that now read as a pass and says why the rest are refused: pass
- Check: 4 check.py and git diff --check pass and CHANGELOG Unreleased names the change: pass
- Follow-up: note: plugins/sdlc/scripts/results.py:297 indented wordings with fail... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/fanout.py:1223 dependents of checked_verdict... -> notes.md
