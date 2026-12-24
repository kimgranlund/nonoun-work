---
id: T-1302
issue: 675
title: "sdlc: the lanes.py tests run in jobs of even length"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1298]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-23
claimed_by: nonoun-author 2026-12-23
branch: lane/T-1302-t1302
worktree: ../nonoun-work.wt/T-1302-t1302
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
No `lanes.py` test job decides how long the full check takes.

## Context
The plan and its numbers: `docs/planning/sdlc/landing-refactor.md`.

In the full check of 2026-12-23 `lanes-2` took 2,538 s and `lanes-1` 1,357 s. The next longest job, `ticket_issues`, took 1,079 s. `shards.py` packs cases by the weight each `@cases(N)` declares, and those weights no longer match the real times.

## Acceptance criteria
- [ ] 1. The report lists the measured seconds of every `lanes.py` case, taken on the base.
- [ ] 2. The weights match those times, a case too long for one job is split by its rows, and `check.sh` has as many `lanes-<n>` jobs as needed. In one run of the `lanes` jobs side by side none takes more than 900 s; the report gives each time and the load average.
- [ ] 3. No assertion or planted fault is added, dropped or changed: `lanes.py selftest` prints the same set of `ok:` lines as on the base, times and temporary paths aside.
- [ ] 4. The `shards-closure` job passes.

## Constraints
- Starts after T-1298 has landed.
- No GitHub writes, no CI, no paid calls, no installs.
- Files: `plugins/sdlc/scripts/lanes.py`, `plugins/sdlc/scripts/check.sh`
- Shared: `changelog.d/**`, `docs/references/sdlc-internals.md`

## Outcome

2026-12-23 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 6f5e396d4cf2
- Changed: see commits
- Commits: 7560c12 T-1302: sdlc: the lanes.py tests run in jobs of even length; 67e25f4 T-1302: lanes.py tests run in six jobs of even length; ef8607e T-1302: record lane T-1302-t1302
- Check: 1 The report lists the measured seconds of every `lanes.py` case, taken on the base: pass
- Check: 2 Weights match, the long case is split by rows, enough jobs, none over 900 s side by side: pass
- Check: 3 Same set of `ok:` lines, no assertion or planted fault changed: pass
- Check: 4 The `shards-closure` job passes: pass
- Follow-up: note: docs/work/1302-lanes-tests-in-even-shards/skips.md:1 is untracked... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/lanes.py:9080 rule proof repeated: with the... -> notes.md
