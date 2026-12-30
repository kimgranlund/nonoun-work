---
id: T-1476
issue: 949
title: "design: brand-system answers through a linked folder, and two design checks say what they cover"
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
A brand-system command never ends in silence with exit code 0.

## Intent
- Do: repair the start test of the script and close two gaps in the design checks.
- Non-goals: a change to what `brand-system` accepts or prints when it is called directly.
- Done when: the criteria below hold.

## Context
Seen on 2026-12-29: `node <folder>/scripts/brand-system.mjs validate /nonexistent` prints `"status": "missing"` and exits 3. Through a symbolic link to the skill folder the same command prints nothing and exits 0, because line 264 of `brand-system.mjs` compares `path.resolve(process.argv[1])` with the real path. T-1439 (#877) repaired the other design commands. Rows 1840 and 1975 of `docs/reports/2026-12-30-open-notes-design.md` are still true: `guide-probe.mjs` is in no list of `scripts/check-design-browser.sh`, and the imports that `style-proof.mjs` puts together at run time escape the search for paths between skills.

## Acceptance criteria
- [ ] 1. Through a linked folder, also one with a space in its name, `validate`, `discover` and `lookup` print the same and end with the same code as when called directly. A case holds it and is red with the code of today.
- [ ] 2. Importing the script from another module still runs no command.
- [ ] 3. A search over all scripts of the design plugin finds no other start test of this kind, and a check keeps it so.
- [ ] 4. `guide-probe.mjs` is in the list of browser checks, or the list names it as left out with the reason. A new browser script that is in neither turns a check red.
- [ ] 5. The two folders that `style-proof.mjs` takes as arguments are named where the paths between skills are recorded, or the report shows why nothing has to be recorded.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/brand-system/scripts/**`, `scripts/check-design.sh`, `scripts/check-design-browser.sh`, `scripts/test-design-browser.sh`, `plugins/design/AGENTS.md`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Built by codex in PR #954, checked by nonoun-author at d70c28074, merged with c70ee9019. Read in full, the risky parts tried. The joined batch showed one more script with the same fault, and I repaired it.) · verifier: none · base: none
- Changed: see commits
- Commits: none
