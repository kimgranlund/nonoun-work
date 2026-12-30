---
id: T-1516
issue: 1022
title: "repository: the design gate says its result in a few lines"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A reader sees at once what the design gate chose, what failed and what did not run.

## Intent
- Do: the output of `scripts/check-design.sh`.
- Non-goals: a change of what it checks or of its exit code.
- Done when: the criteria below hold.

## Context
The gate prints one long line for every browser script it does not run by itself, 13 lines with paths and reasons, in every run. With `--changed` it also prints the whole list of about 100 scripts and the checks that read them. A fault stands between them. In the batch after 1.0.98 three faults were on lines 31, 76 and 85 of more than 190.

## Acceptance criteria
- [ ] 1. By default the output has: what changed, one line for each check, one line with the number of scripts that are left out, and the result. `--verbose` prints everything as today.
- [ ] 2. All faults are repeated together at the end, each with its first failing lines and the command to run only that check again.
- [ ] 3. A script that no check starts still makes the gate fail, and its line is never shortened.
- [ ] 4. The last line keeps its form, because `scripts/release-check-local.py` reads it. A case holds that.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `scripts/check-design.sh`, `scripts/test-design-browser.sh`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1516: The design gate says its result in a few lines, with the command for each failure. The joined batch of 21 passed 172 selected checks and 89 checks of the design gate on the Mac. Commit e47328d7d391ddee66d51797b358476dc79a3642 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
