---
id: T-1586
issue: 1170
title: "design: the narrow window check also reads the widths at which the page changes"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A layout that breaks only between two of the usual widths is found without a person who adds the width.

## Intent
- Do: Compare two ways of choosing the widths in the conditions check of ui-geometry, and build the better one.
- Non-goals: Another check of the layout, container queries that depend on the size of a part, changes to what counts as a fault.
- Done when: the criteria below hold.

## Context
The check reads a fixed list of widths. A fault that lies wholly between two of them prints nothing. Seen: `#nav { min-width: 700px }` that a media query drops under 600px. The guide says to add a width at each breakpoint. The open question is line 2501 of `docs/work/NOTES.md`, and the report of T-1579 recommends the comparison.

## Acceptance criteria
- [ ] 1. The report compares a denser fixed list with widths read from the page's own media queries, on the case above and on at least three real or example pages of this repository: faults found, number of widths and seconds.
- [ ] 2. The case above is found with the default values after the change.
- [ ] 3. If widths are read from the page: both sides of each breakpoint are read, em and rem breakpoints and ranges are understood, and a style sheet that cannot be read is named in the result.
- [ ] 4. The number of widths has an upper limit, and a page that reaches it is told which widths were left out.
- [ ] 5. A page without a fault prints none, and the output for the present test pages changes only by the widths that were read.
- [ ] 6. The guide says in `references/conditions.md` how the widths are chosen and what can still be missed. New rules have cases that are red without them.

## Constraints
- Files: `plugins/design/skills/ui-geometry/scripts/conditions.mjs`, `plugins/design/skills/ui-geometry/scripts/conditions.js`, `plugins/design/skills/ui-geometry/scripts/conditions.test.mjs`, `plugins/design/skills/ui-geometry/scripts/check-conditions-browser.mjs`, `plugins/design/skills/ui-geometry/references/conditions.md`
- Shared: `plugins/design/changelog.d/**`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1586: The narrow window check reads the widths of the page's own media queries and names every width and style sheet it left out. The full browser run on a real Mac passed too. Commit 0d22d22e938953052ddb26dd461a8cd94b34179f is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
