---
id: T-1672
issue: 1347
title: "repository: the landing command takes a written approval for a loosened check"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-01
---

## Goal
A batch whose loosened check a person approved lands with the same command as every other batch.

## Intent
- Do: Give `scripts/land-batch.py` a way to take the approval text for the exact lines that `loosened.py signs` prints, and keep that text with the landing.
- Non-goals: A general way past a failed check; an approval the command writes itself; a change of what `loosened.py` reports.
- Done when: the criteria below hold.

## Context
On 1 January a batch added five tests that run only on Linux. `loosened.py signs` named them as more skipped tests, the maintainer's rule approved that line, and the batch still had to be landed by hand, because `judge()` stops at every sign. The preview also shows the sign only after main was merged into the trial. `lanes.py finish --approved` already asks for an approval in the form `<who: why>`.

## Acceptance criteria
- [ ] 1. With a sign and no approval the command stops as today, and the preview already names the sign before anything is changed.
- [ ] 2. With an approval the command lands only when the lines printed now are exactly the lines the approval names. One more, one fewer or a changed count stops it.
- [ ] 3. The approval names who and why. An empty or nameless text is refused.
- [ ] 4. The approved lines and the text are printed and kept in the landing record, and a repeated run after an interruption does not ask again for the same lines.
- [ ] 5. No other check can be approved this way: a planted long dash and a failed document check still stop the landing with an approval given.

## Constraints
- Files: `scripts/land-batch.py`, `scripts/test_land_batch.py`, `docs/references/maintainer-guide.md`
- Shared: `changelog.d/**`

## Outcome

2027-01-01 · lane: full L2 · verdict: closed by reason (T-1672: The approval is limited to the exact lines and is kept for a resumed landing. The landing test is green on the Mac. Commit 95c7d6f5fab93d7a7537c03fcc5ea49244cb46aa is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
