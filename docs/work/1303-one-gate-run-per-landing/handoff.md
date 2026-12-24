---
id: T-1303
issue: 676
title: "sdlc: a landing does not test the same code twice"
type: chore           # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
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
