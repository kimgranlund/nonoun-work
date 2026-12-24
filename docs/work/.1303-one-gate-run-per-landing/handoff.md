---
id: T-1303
issue: 676
title: "sdlc: a landing does not test the same code twice"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1302]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-23
claimed_by: nonoun-author 2026-12-23
branch: lane/T-1303-t1303
worktree: ../nonoun-work.wt/T-1303-t1303
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`lanes.py finish` runs the land gate once when nothing but the ticket's own records changed since that run.

## Context
The plan and its numbers: `docs/planning/sdlc/landing-refactor.md`.

`finish` runs the gate on the merged code in `fanout.py land`, closes the ticket there, and runs it again in `fanout.py settle`. The close changes the tree, so the receipt of the first run does not count for the second. The maintainer approved skipping that second run on 2026-12-23, for this case only. Later that day the maintainer decided that the section a close adds to the notes file counts as the ticket's own records: 39 of the last 40 closes added one.

## Acceptance criteria
- [ ] 1. When the first run was green and the commit to settle differs from the one it tested only in the ticket's own record folder, in `lane_generated:` files and in the notes file (`docs/work/NOTES.md` here) where that file only gained this ticket's own section, the second run is skipped, and `finish` prints which run it relies on and its log.
- [ ] 2. Any other difference runs the gate again: another file, a commit from main, a changed `land_gate:`.
- [ ] 3. Any other edit of the notes file counts as a difference: a changed or removed line, or an added section of another ticket. A file mode or a symlink counts as a difference. A gate that was red, empty or interrupted never lets the second run be skipped.
- [ ] 4. The extra run with main's gate files (T-1298) stays, and does not stand in for the normal one.
- [ ] 5. Without a `land_gate:` and in a plain `fanout.py land` and `settle` nothing changes.
- [ ] 6. Selftest cases for 1 to 4, each failing when its rule is removed. The report gives the time of a landing before and after.

## Constraints
- Starts after T-1302 has landed.
- No GitHub writes, no CI, no paid calls, no installs.
- Files: `plugins/sdlc/scripts/lanes.py`, `plugins/sdlc/scripts/fanout.py`, `plugins/sdlc/scripts/gate_receipt.py`, `docs/planning/sdlc/write-areas.md`
- Shared: `changelog.d/**`, `docs/references/sdlc-internals.md`, `plugins/sdlc/references/worktrees.md`, `plugins/sdlc/AGENTS.md`

## Outcome

2026-12-24 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: d619f2b3498b
- Changed: see commits
- Commits: 3bc00aa T-1303: tests for a moved submodule and for receipts turned off in --root; 52ec38c T-1303: a landing does not test the same code twice; 1d889da T-1303: the notes a close adds count as the ticket's records; f72e95a T-1303: record lane T-1303-t1303
- Check: 1 A green first run followed only by record, lane_generated and own-notes-section changes skips the...: pass
- Check: 2 Any other difference runs the gate again: pass
- Check: 3 Notes edits, file mode, symlink, red, empty or interrupted gate count: pass
- Check: 4 The T-1298 extra run stays and does not stand in for the normal one: pass
- Check: 5 Without land_gate and in plain land and settle nothing changes: pass
- Check: 6 Selftest cases for 1 to 4, each failing when its rule is removed, and the landing time: pass
- Deviation: loosened check approved: Kim Granlund: Skip the repeat (Recommended), 2026-12-23, and Count the added notes (Recommended), 2026-12-24: no second gate run when only the ticket's own records, its notes section and generated files changed since a green first run: `plugins/sdlc/scripts/lanes.py` (with `fanout.py` and `gate_receipt.still_green`): `finish` no longer runs `land_gate:` a second time at settle when only the ticket's record folder, `lane_generated:` files and the ticket's own notes section changed since a green first run (approved by the maintainer per the handoff, 2026-12-23).
- Follow-up: note: docs/planning/sdlc/landing-refactor.md:15 still says a landing runs... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/fanout.py:145 --receipt, --records and... -> notes.md
- Follow-up: note: docs/work/1303-one-gate-run-per-landing/handoff.md in the lane is... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/gate_receipt.py:319 with several --gate, no... -> notes.md
- Follow-up: note: check.sh --changed was not run: no criterion names it and the... -> notes.md
- Follow-up: note: two selftest loops and one shard run passed the 590 s foreground... -> notes.md
