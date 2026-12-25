---
id: T-1314
issue: 687
title: "sdlc: a verifier report rewritten after it was recorded is not passed over in silence"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1301]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-24
claimed_by: nonoun-author 2026-12-24
branch: lane/T-1314-t1314
worktree: ../nonoun-work.wt/T-1314-t1314
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`dispatch.py record` says so when the report of a recorded verifier is no longer the one it recorded.

## Context
Since T-1296 `record` on a completed verifier exits 0 and prints `repriced` when its cost grew. When the resumed verifier also rewrote its report, `result_sha256` stays the old one and the new text is not validated (`reprice_row` in `dispatch.py`), so a caller reads exit 0 as "the new verdict counts". `record --update` re-reads a report, for builder, ui-designer and solo only.

## Acceptance criteria
- [ ] 1. When the report file of a completed verifier differs from `result_sha256`, `record` still updates the cost, then exits 2 and says that the new report is not recorded and that a new verdict needs a new verifier run.
- [ ] 2. An unchanged report behaves as today: exit 0, `repriced` or nothing.
- [ ] 3. `lanes.py finish` never lands on a report that differs from the recorded one. If it already refuses, the report shows the case that proves it.
- [ ] 4. Each rule has a selftest case that fails without it.

## Constraints
- Starts after release 1.0.88 (maintainer decision 2026-12-24).
- No GitHub writes, no CI, no paid calls, no installs.
- Files: `plugins/sdlc/scripts/dispatch.py`, `plugins/sdlc/scripts/lane_landing.py`, `plugins/sdlc/scripts/lanes_tests/landing.py`
- Shared: `changelog.d/**`, `docs/references/sdlc-internals.md`

## Outcome

2026-12-24 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L2 (opus) · base: 00fd2cd8e3ce
- Changed: see commits
- Commits: 2e1f580 T-1314: a verifier report changed after it was recorded is refused; 795ef74 T-1314: finish did not refuse a rewritten report, so its two files join the claim; cbe0946 T-1314: record lane T-1314-t1314
- Check: 1 A changed report of a completed verifier: cost updated, then exit 2 with both messages: pass
- Check: 2 An unchanged report behaves as today: pass
- Check: 3 `lanes.py finish` never lands on a report that differs from the recorded one: pass
- Check: 4 Each rule has a selftest case that fails without it: pass
- Follow-up: note: check.sh --changed was not rerun here; no criterion names it, no... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/lane_landing.py:456 compares the report once... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/lane_landing.py:460 advises a new prepare... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/dispatch.py:2460 settle-held appends to a... -> notes.md
