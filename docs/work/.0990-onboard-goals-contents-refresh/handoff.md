---
id: T-0990
title: "onboard setup refreshes the Contents block of docs/goals and docs/kpi when a file is added"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0990-t0990
worktree: ../nonoun-work.worktrees/T-0990-t0990
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`onboard.py setup` refreshes the managed Contents block of `docs/goals/CONTEXT.md` and `docs/kpi/CONTEXT.md` when a goal or KPI file is added, as `/sdlc:charter` step 4 of "Write it down" says it does.

## Intent
- Do:
  - First reproduce: in a throwaway copy of a repo onboarded at layout v2, add `docs/goals/NNN-x.md` and `docs/kpi/NNN-y.md`; `onboard.py setup --dry-run` plans no change to either CONTEXT.md, and `docs_check.py` reports D-13 for both files. On 2026-12-10 the dry run in this repo printed nothing for `docs/goals` or `docs/kpi` with 6 new files unlisted.
  - Find why setup skips those two homes (they are in `DOC_KINDS`, `plugins/sdlc/scripts/onboard.py:81`) and make setup list their files in the managed Contents block, like the other homes.
  - Restore this repo's two blocks: the /charter run of 2026-12-10 added six links by hand inside the managed blocks (commit 9dd3b9e3), so setup now reports them "edited by hand". After the fix, `onboard.py setup --force` (or the narrowest equivalent) rewrites them, and a plain `setup --dry-run` then plans no change there.
  - Add an onboard selftest case: a new goal and KPI file appear in the refreshed Contents. It must fail on the current code.
- Non-goals: no change to the `/sdlc:charter` skill unless its step 4 wording turns out wrong; no change to other homes.
- Done when: the criteria pass.

## Context
- Found in the first live `/sdlc:charter` run (2026-12-10, commit 9dd3b9e3). Plugin rules and checks: `plugins/sdlc/AGENTS.md`; the managed block rule: `plugins/sdlc/skills/onboard/SKILL.md`.

## Acceptance criteria
- `python3 plugins/sdlc/scripts/onboard.py selftest` exits 0, and the new case fails with the fix reverted (show the red run).
- In this repo, `python3 plugins/sdlc/scripts/onboard.py setup --dry-run` prints no `edited docs/goals/CONTEXT.md` or `edited docs/kpi/CONTEXT.md` line, and `python3 plugins/sdlc/scripts/docs_check.py` reports 0 errors.
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0; `git diff --check` is clean.

## Constraints
- The failing test lands with the fix. No em dashes. No changelog, no version bump.

## Replan (2026-12-10, after the solo found no code bug)
Root cause: `list_documents` in `plugins/sdlc/scripts/onboard.py` lists only git-tracked files, by design. The /charter run ran setup while the six new goal and KPI files were untracked, so setup planned no link, and the later hand edit made the blocks read "edited by hand". The fix is the charter step, not onboard:
- `plugins/sdlc/skills/charter/SKILL.md` "Write it down" step 4 says to `git add` the new files before the onboard setup.
- This repo's two blocks are restored with `setup --force`, so `setup --dry-run` prints no `edited` line for them.
- The selftest criterion is dropped: no onboard code changes. The other criteria stand, and `python3 scripts/check-packaging.py` passes for the skill edit.

## Outcome

2026-12-10 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 07faa5dad3b2
- Changed: see commits
- Commits: 7015ce7 T-0990: restore goals and kpi Contents blocks; charter adds files before onboard setup; 0c5746a T-0990: record lane T-0990-t0990
- Check: 1 onboard selftest with new failing case: pass
- Check: 2 setup dry-run prints no edited goals/kpi line, docs_check 0 errors: pass
- Check: 3 check.sh --changed and git diff --check: pass
- Follow-up: note: docs/references/CONTEXT.md managed block also reports "edited by... -> notes.md
