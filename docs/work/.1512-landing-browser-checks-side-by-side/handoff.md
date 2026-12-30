---
id: T-1512
issue: 1018
title: "repository: a landing runs its browser checks side by side"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
The browser checks of a landing take less time on a free machine.

## Intent
- Do: `scripts/check-design.sh` passes a number of checks at once to `scripts/check-design-browser.sh`.
- Non-goals: other checks, a change of which checks a landing chooses.
- Done when: the criteria below hold.

## Context
A landing runs the browser checks of the changed skills one at a time. On 30 December 7 checks took 902 s for the change of T-1485. The suite can already run two or three at once (`--jobs`, T-1459): three whole runs with three at once took 1,165 s against 1,657 s with two, with the same results.

## Acceptance criteria
- [ ] 1. The landing runs up to three at once. With fewer than 12 cores it runs one at a time, as today. `DESIGN_BROWSER_JOBS` sets another number from 1 to 3, and any other value is refused with the reason.
- [ ] 2. Checks that must run alone still do.
- [ ] 3. The output names the number that was used, and why.
- [ ] 4. A failed check stops the landing with the name of the check, also when others still run. No process is left behind.
- [ ] 5. Without Playwright and in GitHub Actions nothing changes.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `scripts/check-design.sh`, `scripts/test-design-browser.sh`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1512: A landing runs up to three browser checks side by side on a machine with enough cores. The joined batch of 21 passed 172 selected checks and 89 checks of the design gate on the Mac. Commit 5ee54a46e19d6b4c2d12ccd4ce19315433c251a8 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
