---
id: T-1529
issue: 1043
title: "sdlc: three outputs say what they leave out"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A reader is not misled by an empty list, an old number or a missing line.

## Intent
- Do: three small texts.
- Non-goals: a change of what is counted, removed or decided.
- Done when: the criteria below hold.

## Context
The review of 55 open choices (#1031, `docs/reports/2026-12-30-open-choices.md`) found three repairs without a choice: S32, S1781 and S2125.

## Acceptance criteria
- [ ] 1. `dispatch.py status` with only a solo run says that the list covers attempt files and where the history of runs is. With an attempt nothing changes.
- [ ] 2. `solo_stats.py` says beside its numbers when records from before the stricter reading of verdicts are in them. The verdicts themselves do not change.
- [ ] 3. `plugins/sdlc/references/while-work-runs.md` says that a finished workspace that is locked is not on the list for removal, and names the command that closes it. The preview in the text is a real output.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/dispatch.py`, `plugins/sdlc/scripts/solo_stats.py`, `plugins/sdlc/references/while-work-runs.md`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1529: The three outputs now say what they leave out. The joined batch of 21 passed 172 selected checks and 89 checks of the design gate on the Mac. Commit a74ea4d9f0dadefa58188c3bcd36aef7000d9453 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
