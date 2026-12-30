---
id: T-1532
issue: 1050
title: "sdlc: files stay reserved until the workspace is closed"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
Nobody loses a workspace, or takes over reserved files, by surprise.

## Intent
- Do: keep a finished lane while it holds reserved paths, and say what frees them.
- Non-goals: freeing files because GitHub says merged.
- Done when: the criteria below hold.

## Context
Decided by the maintainer on 2026-12-30, on the review of the open choices (#1031, `docs/reports/2026-12-30-open-choices.md`, question 3): "Clear handover (Recommended)". With `write_areas: on` a sweep today removes the lane of a finished ticket although it still holds reserved paths (note 1984). After a squash or rebase the reservations stay, and that is right (notes 2226, 2227), but the message does not say what to do.

## Acceptance criteria
- [ ] 1. `lanes.py sweep` keeps a lane that holds reserved paths, also when its ticket is done, and prints the command that closes it.
- [ ] 2. `finish` and a named `close` free the paths as today.
- [ ] 3. A claim that is refused because of a finished lane, or of one merged by squash or rebase, names that lane, says that it is finished, and prints the same command.
- [ ] 4. The lines about this in the help of `lane_closing.py` and in `worktrees.md` say the same.
- [ ] 5. Each rule has a case that is red without it.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/lane_closing.py`, `plugins/sdlc/scripts/lane_claims.py`, `plugins/sdlc/scripts/lane_opening.py`, `plugins/sdlc/scripts/lanes_tests/closing.py`, `plugins/sdlc/scripts/lanes_tests/claims.py`, `plugins/sdlc/AGENTS.md`
- Shared: `changelog.d/**`, `plugins/sdlc/references/worktrees.md`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1532: Read in full. In batch 3 the long check (46 jobs) and the design check passed on the joined commit. Commit 4fa6570f64f0c0d5b86b116dd33a6b9cf26a81ee is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
