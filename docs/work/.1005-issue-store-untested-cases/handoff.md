---
id: T-1005
title: "Selftest the issue store on an unnumbered root and an issue closed by hand"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-13
claimed_by: nonoun-author 2026-12-13
branch: lane/T-1005-t1005
worktree: ../nonoun-work.worktrees/T-1005-t1005
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
The GitHub issue store (T-0997) has selftest cases for a ticket root without numbered folders and for a ticket issue closed by hand on GitHub, before this repository runs the live `migrate-issues --apply`.

## Context
- The T-0997 step 1 verifier (2026-12-13, decide note): no selftest case runs an unnumbered root (a closed entry is named `.<slug>`, which `DOT_RE` does not match; the roadmap render and the `known` duplicate check in `cmd_close` are unchecked there) or an issue closed by hand on GitHub (the label fallback in `tickets.py` merged_set, about lines 2436 to 2438).
- Maintainer decision 2026-12-13: file one L2 ticket and run it before the live migration.

## Acceptance criteria
- A `ticket_issues.py selftest` case on an unnumbered root: new, claim, close and roadmap run against the fake gh, and check is ok; a mutated copy that drops the unnumbered handling goes red.
- A case where the fake closes a ticket issue with no `status:` label change (closed by hand): the merged set shows it done, a dependent claim passes, and roadmap lists it closed; a mutated copy without the label fallback goes red.
- Every gh call stays on the fake; `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.

## Outcome

2026-12-13 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 35f7223ee094
- Changed: see commits
- Commits: 39ec702 T-1005: issue store selftests for an unnumbered root and an issue closed by hand; strip_prefix fix; aef2c87 T-1005: record lane T-1005-t1005
- Check: 1 A `ticket_issues.py selftest` case on an unnumbered root (new, claim, close, roadmap on the fake ...: pass
- Check: 2 A case where an issue is closed by hand (no `status:` label change): merged set shows it done, a ...: pass
- Check: 3 Every gh call stays on the fake; `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` ex...: pass
- Follow-up: note: tickets.py:3964 strip_prefix fix is a behavior change in a shipped... -> notes.md
- Follow-up: note: no builder report exists in the artifacts dir; claims were checked... -> notes.md
