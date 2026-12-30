---
id: T-1535
issue: 1053
title: "design: ship-digest is checked in the browser with a real day"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A page made from real release data is known to work, not only one from the sample.

## Intent
- Do: run the browser part of the check with the recorded real day too.
- Non-goals: new cases for the page; a new recorded day.
- Done when: the criteria below hold.

## Context
Decided by the maintainer on 2026-12-30, on the review of the open choices (#1031, `docs/reports/2026-12-30-open-choices.md`, question 2): "Extend the checks (Recommended)". The recorded day `digest-2026-12-19.json` runs only in the Node part (`@digest-day`), and the browser part uses the sample (note 1999).

## Acceptance criteria
- [ ] 1. The browser suite runs the existing browser cases on the recorded day as well, as its own entry in `--list`.
- [ ] 2. The entry runs when `ship-digest` or the recorded day changes.
- [ ] 3. A fault that only the real day shows is found: the report names the one that was tried.
- [ ] 4. The time it adds is measured and stands in the list of durations. The cloud session writes [U] when it cannot measure.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `scripts/check-design-browser.sh`, `scripts/check-design.sh`, `plugins/design/skills/ship-digest/scripts/check.mjs`, `plugins/design/AGENTS.md`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1535: Read in full. In batch 4 the long check (173 jobs) and the design check (56 checks) passed on the joined commit. Commit b587b22ec64caa4572fb089f37f41bf83d012260 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
