---
id: T-1318
issue: 691
title: "sdlc: recording a builder's run removes its scratch folder"
type: bug             # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: [T-1301, T-1307]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-24
claimed_by: nonoun-author 2026-12-24
branch: lane/T-1318-t1318
worktree: ../nonoun-work.wt/T-1318-t1318
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Scratch folders of finished builders do not pile up in the temp directory.

## Context
Since T-1307 the prompt of `solo_run.py run` names one scratch folder per run. `dispatch.py record` removes the folder of other roles (`sweep_tmp`), but its solo branch never does, and with no owner marker the crash sweep only reports it.

## Acceptance criteria
- [ ] 1. `dispatch.py record` and `advance` remove the scratch folder of the solo run they record, also with `--no-result`. Nothing outside that folder is removed, and a path that is not under the scratch root of the run's tree is refused as `sweep_tmp` does.
- [ ] 2. The folder comes from the dispatch record, which `solo_run.py run` writes. A record without it removes nothing.
- [ ] 3. A run that is not recorded because its report is missing keeps the folder, and so does recording the same run again for its cost while the builder may be at work.
- [ ] 4. The prompt says that the folder is removed when the run is recorded.
- [ ] 5. Each rule has a selftest case that fails without it.

## Constraints
- Starts after release 1.0.88 (maintainer decision 2026-12-24).
- No GitHub writes, no CI, no paid calls, no installs.
- Files: `plugins/sdlc/scripts/dispatch.py`, `plugins/sdlc/scripts/solo_run.py`
- Shared: `changelog.d/**`, `docs/references/sdlc-internals.md`
