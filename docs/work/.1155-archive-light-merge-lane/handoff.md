---
id: T-1155
issue: 355
title: "docs: archive the built light-merge-lane plan"
type: chore           # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1155-t1155
worktree: ../nonoun-work.worktrees/T-1155-t1155
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Move `docs/planning/light-merge-lane.md` to `docs/planning/archive/` now that its content is built (T-0481), so `docs_check.py` no longer reports D-8.

## Context
- `docs_check.py` warns: `D-8 docs/planning/light-merge-lane.md: status accepted for more than 30 days; move to archive/ after its content is promoted`.
- The file's own header says T-0481 built it (`fanout.py` gate class, `--light-gate`, `cover`, `settle --require-covered`).
- Follow `docs/CONTRIBUTING.md` for archiving: status line, `archive/` location, and the folder's `INDEX.md` or `CONTEXT.md` listing.
- outcome metric: `python3 plugins/sdlc/scripts/docs_check.py` D-8 count, before: 1.

## Acceptance criteria
- The file sits under `docs/planning/archive/` with the status the docs contract requires for an archived plan, and no link in the repository points at the old path (`git grep -n 'planning/light-merge-lane.md'` outside `docs/work/.*` finds only the new path).
- If a fact in it is not yet in a spec or reference (the gate-class rule, the owner-approval rule), it is promoted there first, in one place.
- `python3 plugins/sdlc/scripts/docs_check.py` shows 0 errors and no D-8; `git diff --check` passes.

## Outcome

2026-12-19 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 1482e8c49066
- Changed: see commits
- Commits: e4b146f T-1155: archive the built light-merge-lane plan; b703a40 T-1155: record lane T-1155-t1155
- Check: 2 Facts not yet in a spec or reference are promoted first, in one place: pass
- Check: 3 `docs_check.py` shows 0 errors and no D-8; `git diff --check` passes: pass
- Follow-up: note: docs/work/1155-archive-light-merge-lane/handoff.md criterion 1... -> notes.md
- Follow-up: note: docs/planning/CONTEXT.md:3 now carries an inline rationale for... -> notes.md
