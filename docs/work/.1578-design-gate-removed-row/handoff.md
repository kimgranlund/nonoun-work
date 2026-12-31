---
id: T-1578
issue: 1151
title: "repository: a row taken out of the design gate is noticed"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
Nobody can take the tests of a design skill out of the gate without the gate saying it.

## Intent
- Do: Let `scripts/check-design.sh --changed` keep the script audit for a skill whose last row leaves the table CHECKS.
- Non-goals: New checks, another format of the tables, the browser gate.
- Done when: the criteria below hold.

## Context
When `check-design.sh` itself is in the change, the skills to check come from the first column of CHECKS. When the only row of a skill is removed there, the skill is also left out of the audit that reports scripts which no job ran. The check of T-1541 noted this. The full run without `--changed` may already see it, so try that first.

## Acceptance criteria
- [ ] 1. The report shows the behaviour today with one row removed, once with `--changed` and once in the full run.
- [ ] 2. With `--changed`, a skill folder that has check scripts and lost its last row gives a finding that names the skill.
- [ ] 3. A skill folder without check scripts, and a skill folder that was deleted together with its row, give no finding.
- [ ] 4. The case is in the test of the gate and is red without the repair. No existing case is changed.

## Constraints
- Files: `scripts/check-design.sh`, `scripts/check-skill-tests.py`, `scripts/test-design-browser.sh`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1578: Read in full; all 53 design checks passed on the joined tree with the full list of scripts audited. Commit 77cda229fb1b0511661280726438c3fbbbafe70a is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
