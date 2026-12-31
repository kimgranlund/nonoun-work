---
id: T-1596
issue: 1197
title: "repository: the code gives one answer in every Python version"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A difference between Python versions is found before the release check.

## Intent
- Do: Run the whole fast check on Linux with a new Python, and look for code whose answer depends on the version.
- Non-goals: A new need for any package; a change to the GitHub workflows; support for a Python older than 3.9.
- Done when: the criteria below hold.

## Context
The Linux check of release 1.0.100 went red on 31 December. Python 3.12 and later parse JSON that is nested 600 levels deep, and older versions stop there with a `RecursionError`, so `product-metadata` gave two verdicts on one page. The Mac that runs our checks has Python 3.9. The repair is `4baf37a55`. Your cloud machine has Linux and Python 3.13, so it can see such a fault for nothing.

## Acceptance criteria
- [ ] 1. `bash plugins/sdlc/scripts/check.sh --fast` ran once on main with Python 3.13 on Linux. The report names the commit, the jobs that failed or did not run, and why.
- [ ] 2. Every place that catches `RecursionError` or relies on a limit of the interpreter is listed with a verdict: the answer is the same in each version, or it is not. One that is not gets a limit of its own and a case.
- [ ] 3. The report looks for other known differences in the shipped scripts: the text of error messages that a test compares, `argparse` output, date parsing, `ast` and `tarfile`. It names what was searched.
- [ ] 4. A failure that comes only from the cloud machine is named as such and changes no code.
- [ ] 5. The report says how long the run took and whether you can repeat it for each release candidate.

## Constraints
- Files: `plugins/*/skills/*/scripts/**`, `plugins/sdlc/scripts/**`, `scripts/**`
- Shared: `changelog.d/**`, `plugins/design/changelog.d/**`, `plugins/context/changelog.d/**`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1596: The replay of all shipped readers holds: deep JSON gets one verdict on every Python version. Green in 178 jobs and 27 design checks. Commit 4e239634facb382fd90534e6510cb512a2d5186d is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
