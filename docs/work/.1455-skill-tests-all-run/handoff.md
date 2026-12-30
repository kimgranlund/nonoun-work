---
id: T-1455
issue: 905
title: "repository: every test of a skill is run by a check"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
A test file in a skill cannot stay unused without somebody noticing.

## Intent
- Do: list the test, check and proof scripts of all skills with the job that runs each; add the forgotten ones; make the list a check.
- Non-goals: new tests; browser checks in GitHub CI.
- Done when: the criteria below hold.

## Context
Checks find their tests in different ways: by name, by a pattern, by a folder. A search for the file names in the scripts of the checks finds no mention for about 65 such files on 2026-12-29. Most of these run through a pattern, but nobody can say so for each. While checking `compare_outputs.py` we found a test that no check ran. Begin after #891 is merged, because it changes `check.sh` and `check_select.py`.

## Acceptance criteria
- [ ] 1. The report names for each test, check and proof script under `plugins/*/skills/*/` the job that runs it, or `none`. It was found by watching a run, not by reading names.
- [ ] 2. Each script with `none` now runs in a job, or is named in a list with its reason, for example "needs a browser, run by the browser suite".
- [ ] 3. A new test file that no job runs turns a check red and is named. So does an entry of the list whose file is gone.
- [ ] 4. The check does not run the tests a second time. The report gives the added seconds of the whole check.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `scripts/check-skill-tests.py`, `plugins/sdlc/scripts/check.sh`, `plugins/sdlc/scripts/check_select.py`, `scripts/check-design.sh`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L2 · verdict: closed by reason (Built by codex in PR #922, checked by nonoun-author at 4f1b923cc, merged with c70ee9019. Read in full, the risky parts tried.) · verifier: none · base: none
- Changed: see commits
- Commits: none
