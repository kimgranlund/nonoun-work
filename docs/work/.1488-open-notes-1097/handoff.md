---
id: T-1488
issue: 973
title: "repository: small gaps noted while building four features of 1.0.97"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
The open notes of T-1358, T-1366, T-1399 and T-1400 that a cloud session can settle are settled.

## Intent
- Do: each point below, or a short reason why it stays.
- Non-goals: a real browser other than Chromium, a live analytics account, a new feature.
- Done when: the criteria below hold.

## Context
Read the sections of these four tickets in `docs/work/NOTES.md`, lines 2636 to 2680 or so. The points below were chosen from them and from the check reports.

## Acceptance criteria
- [ ] 1. `README.md` names where `onboard.sh` lies after an installation in Codex, or says how to find it there. The path was read from a real installation or from the documentation of Codex, and the report says which.
- [ ] 2. The case in `plugins/dev-tools/skills/google-analytics/tests/verify-consent.mjs` that waits for a late answer passes on a machine that is three times as slow, and still fails when the wait is removed. Show both with a delay you add.
- [ ] 3. Two learnings with the same words and different evidence stay two entries with their own answers on the page of `ship-digest`, also after a rebuild in which one of them is gone. No answer moves to the other. If this already holds, the report shows the case.
- [ ] 4. An older `design` plugin beside a newer `sdlc` says in one line that `design` must be updated, when it refuses the output of the collector for fields it does not know.
- [ ] 5. Each other row of these four sections has one line in the report: settled earlier, needs a person, needs a real browser, or a ticket of its own.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `README.md`, `plugins/dev-tools/skills/google-analytics/tests/verify-consent.mjs`, `plugins/design/skills/ship-digest/**`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1488: Read at this commit, no finding. The joined checks of all 20 changes passed: 168 jobs, the design gate and the browser checks of the changed skills. Commit 16a8f99058334193b9c319356f045dfcfee84cab is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
