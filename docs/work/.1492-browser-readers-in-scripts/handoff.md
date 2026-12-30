---
id: T-1492
issue: 983
title: "repository: a landing also starts the browser checks in scripts/ that use a changed skill"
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
A changed skill starts every browser check that uses it, also one that stands in the `scripts/` folder of the repository.

## Intent
- Do: the search for readers in `scripts/check-design.sh` (T-1429) covers the browser scripts of the repository.
- Non-goals: a run of the whole suite at each landing, a change of what a full run holds.
- Done when: the criteria below hold.

## Context
T-1475 changed how `explore-variants` shows a held note. `scripts/check-creative-workflow.mjs` builds its page with `explore-variants` and expected the old form. It failed in three browsers, and only the full run before 1.0.98 saw it. The search for readers looks at `plugins/design/skills/*.mjs` and `*.js` only, so `creative-team/workflow` is not chosen for a change of `explore-variants`.

## Acceptance criteria
- [ ] 1. A change of `explore-variants` chooses `creative-team/workflow` in all its engines, beside the checks it chooses today. A case is red without the repair.
- [ ] 2. Every id of the inventory whose command runs a file of the root `scripts/` is covered, and the report lists each with the skills it reads. No list by hand that can go stale without a red check.
- [ ] 3. A change of a skill that no root script reads chooses the same checks as before.
- [ ] 4. The landing prints why a check outside the changed skill was chosen.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `scripts/check-design.sh`, `scripts/check-design-browser.sh`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1492: Read at this commit, no finding. The joined checks of all 20 changes passed: 168 jobs, the design gate and the browser checks of the changed skills. Commit 83276c66ead2fdee76dccccf9212e8faa953a3e4 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
