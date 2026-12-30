---
id: T-1530
issue: 1047
title: "sdlc: the starting point of a comparison is fixed before the work begins"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A builder cannot make a fix look more needed by comparing with an older state.

## Intent
- Do: fix the base at the first dispatch and refuse another one afterwards.
- Non-goals: a change of who may correct a result; the proof of red before the fix itself.
- Done when: the criteria below hold.

## Context
Decided by the maintainer on 2026-12-30, on the review of the open choices (#1031, `docs/reports/2026-12-30-open-choices.md`, question 1): "Separate the roles (Recommended)". `base_sha()` in `steps.py` takes any ancestor that a line `base: <sha>` in the handoff names, at any time (note 58).

## Acceptance criteria
- [ ] 1. A `base:` line counts when it stood in the handoff at the first dispatch. The value is then recorded, and every later run of the same step uses the recorded one.
- [ ] 2. A line that is added or changed after that is not used. The output names both values and says how the owner of the lane sets a new start.
- [ ] 3. A repeat, a second builder and a resumed run keep the first base. A merge of `main` into the lane does not move it. One case each.
- [ ] 4. Steps without a `base:` line and results from before this change work as today.
- [ ] 5. Each rule has a case that is red without it.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/steps.py`, `plugins/sdlc/scripts/dispatch.py`
- Shared: `changelog.d/**`, `docs/references/sdlc-internals.md`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1530: The starting point of a comparison stays fixed when somebody edits the handoff later. The joined batch of 21 passed 172 selected checks and 89 checks of the design gate on the Mac. Commit 4543b6a6d767b12f1c2251b98ad3cf329abad135 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
