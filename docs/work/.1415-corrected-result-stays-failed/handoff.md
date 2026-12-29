---
id: T-1415
issue: 806
title: "sdlc: a corrected result no longer stays recorded as failed"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-28
---

## Goal
The record of an independent check matches its result file.

## Intent
- Do: recording again after the file was corrected updates the attempt and keeps a note of the first refusal; a result is checked with the plugin version that will record it.
- Non-goals: accepting a result with a missing part.
- Done when: the criteria below hold.

## Context
The maintainer chose "Ticket it" for learning 36 on the What shipped page on 2026-12-28. T-1244: a sound pass was refused for the layout of one line. The line was corrected and the ticket landed, but the attempt still says failed. The checker had tested its report with an older installed plugin.

## Acceptance criteria
- [ ] 1. After a correction `dispatch.py record` accepts the same attempt, `status` shows it as completed, and the first refusal stays readable. The case fails before the fix.
- [ ] 2. A verdict that was changed from fail to pass in this way is refused.
- [ ] 3. The prompt of a role names the full path of the check script of the checkout that records.

## Constraints
- Files: `plugins/sdlc/scripts/dispatch.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Built by codex in PR #833, checked by nonoun-author at 8da4a3e0d, merged with 5e95ab854. Read and tried with 12 unusual reports. The refusal stays closed, and the first reason is kept. In your branch four cases of the dispatch test were red here, all about a newer installed plugin version on this computer. On the joint branch the whole test is green.) · verifier: none · base: none
- Changed: see commits
- Commits: none
