---
id: T-1451
issue: 897
title: "design: a size rule refuses numbers that are not finite"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
`rule.mjs` refuses a number that is not finite, in every place where it reads one.

## Intent
- Do: say "cannot try" with exit 2 and name the place.
- Non-goals: a new kind of rule; other limits on size.
- Done when: the criteria below hold.

## Context
JSON has no infinity, but `1e999` is valid JSON and is read as Infinity. `plugins/design/skills/ui-geometry/scripts/rule.mjs` accepts it as `round.to`. The output then says `the rule gives NaNpx` with exit 1, which means "a size differs". The header of the script promises exit 2 for a file that it cannot use.

## Acceptance criteria
- [ ] 1. `round.to` of `1e999` gives `cannot try` with exit 2 and names `round`, for the rule of the file and for a formula with its own rounding.
- [ ] 2. The same holds for every other number that the script reads from the rule file and from the lengths file. The report lists the places tried.
- [ ] 3. A formula that comes out as infinity or as no number (a division by zero, for example) never prints `NaNpx` or `Infinitypx`. It names the role and the formula.
- [ ] 4. Each case is in `rule.test.mjs` and goes red without its rule. Rules that worked before give the same output.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/ui-geometry/scripts/rule.mjs`, `plugins/design/skills/ui-geometry/scripts/rule.test.mjs`
- Shared: `plugins/design/changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Built by codex in PR #901, checked by nonoun-author at eacc00db3, merged with 8f6bb7cf8. Read in full, 35 tests pass here.) · verifier: none · base: none
- Changed: see commits
- Commits: none
