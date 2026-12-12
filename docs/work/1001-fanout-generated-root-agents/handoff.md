---
id: T-1001
title: "fanout generated_files includes the root AGENTS.md that roadmap now rewrites"
type: bug             # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-11
claimed_by: nonoun-author 2026-12-12
branch: lane/T-1001-t1001
worktree: ../nonoun-work.worktrees/T-1001-t1001
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
`fanout.py` treats the root `AGENTS.md` routes block as a generated file when it lands lanes, so two lanes whose `tickets.py roadmap` runs both rewrite it do not conflict at land.

## Context
- Found by the T-0996 step 3 verifier (note): `plugins/sdlc/scripts/fanout.py` (~line 1766) `generated_files` lists the roadmap, router and mailbox files that `roadmap` regenerates, but not the root `AGENTS.md`, which `write_roadmap` can now rewrite (T-0996).
- Only repos on the typed set (after `migrate-context`) are affected.

## Acceptance criteria
- `generated_files` includes the root `AGENTS.md` when the repo's layout is typed, and the land path regenerates it rather than merging it by text.
- A fanout selftest case with two lanes that each change a ticket and run `roadmap` lands both without a conflict in the root `AGENTS.md`; a copy without the change goes red.
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.
