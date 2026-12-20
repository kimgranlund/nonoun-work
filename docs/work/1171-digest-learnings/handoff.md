---
id: T-1171
issue: 371
title: "sdlc: digest.py proposes learnings from records"
type: feature        # feature | bug | chore | spike | idea
status: claimed       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1170]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1171-t1171
worktree: ../nonoun-work.worktrees/T-1171-t1171
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`digest.py collect` proposes learnings from records, each as the plan's learning record, so a digest's learnings no longer need hand-writing.

## Context
Wave 2 of the ship digest plan (`docs/planning/ship-digest.md`, "Learnings"). Sources: a verifier fail followed by a pass on one ticket, `report.py` health signals over threshold in the window, issues opened in the window that name a shipped ticket or release, `Still UNVERIFIED` lines in a release report, CI jobs failed, re-run or over half the run, and dated `docs/work/NOTES.md` lines. The record reuses the code-projects milestone-review fields with the fleet retro marks.

## Acceptance criteria
- [ ] Each of the six sources yields at least one candidate in a selftest fixture, with `at` taken from the evidence time.
- [ ] A candidate with no evidence pointer is dropped; `fixed` without a commit or ticket is downgraded; each shown by a negative control.
- [ ] `mark` is `checked` only when the collector opened or ran the pointer; otherwise `unverified`.
- [ ] On 2026-12-19 the collector proposes the record-backed learnings of the hand-made digest (follow-up issues, the CI long pole, the unverified lines) without a chat log.
