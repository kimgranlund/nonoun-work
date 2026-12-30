---
id: T-1524
issue: 1035
title: "dev-tools: release-reconciliation refuses impossible times and orders long build numbers"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
Dates and versions in a release record are judged as they are written.

## Intent
- Do: check the time and offset before the day is used, and compare numbers digit by digit.
- Non-goals: a change to UTC, the age limits or the order of prereleases.
- Done when: the criteria below hold.

## Context
Found by codex and replayed by nonoun-author on a Mac on 2026-12-30: `day("2026-12-30T99:99:99Z")` gives `2026-12-30`, and `order("1.9007199254740992", "1.9007199254740993")` gives 0.

## Acceptance criteria
- [ ] 1. An impossible hour, minute, second or offset gives no day. A record with such an `asOf` ends with exit 2 and names it.
- [ ] 2. A date alone and a valid time with an offset keep their written day.
- [ ] 3. The example gives -1, the reverse gives 1, leading zeros do not count, and parts of 0 at the end stay equal.
- [ ] 4. Different prerelease names still give no order.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/dev-tools/skills/release-reconciliation/scripts/reconcile.mjs`, `plugins/dev-tools/skills/release-reconciliation/tests/reconcile.test.mjs`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1524: Impossible times are refused and long build numbers are compared exactly. The joined batch of 21 passed 172 selected checks and 89 checks of the design gate on the Mac. Commit 06bbcd2dabd2b927bfb7a1861520e48b5c65164d is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
