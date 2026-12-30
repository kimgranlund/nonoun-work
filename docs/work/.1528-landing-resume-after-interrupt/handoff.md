---
id: T-1528
issue: 1042
title: "sdlc: an interrupted landing goes on, and the first check never uses an old result"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A landing that was stopped in the middle goes on with the same command.

## Intent
- Do: recognize the own merge after an interrupt, and add the missing test for the first check.
- Non-goals: trusting any other commit in the integration tree.
- Done when: the criteria below hold.

## Context
Shown in a scratch repository by codex (#1030) and replayed by nonoun-author with the same result on 2026-12-30. The commands are in `docs/reports/2026-12-30-landing-gaps.md`. When a landing stops after its own merge and before it notes the commits, the next start takes the merge for one made by hand and refuses it because of the roadmap (row 2327). The code never reuses a result for the first protected check, but no test holds that (row 2073).

## Acceptance criteria
- [ ] 1. After a stop between the merge and the note, the same command goes on and lands. The case stops it at that place.
- [ ] 2. The merge is trusted only when it can be made again with the same result, files that are generated included. A roadmap changed by hand and any other extra change are still refused, one case each.
- [ ] 3. A case with exactly the same tree and a changed outside state fails when the first check reuses a result. A row in the table of removal tests allows the reuse there and is found by this case.
- [ ] 4. The normal reuse for the later checks works as before.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/lane_landing.py`, `plugins/sdlc/scripts/lanes_tests/landing.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1528: An interrupted landing goes on, and an old result is not used for the first check. The joined batch of 21 passed 172 selected checks and 89 checks of the design gate on the Mac. Commit b371566a635af46e87320c1d2d05be49c008f268 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
