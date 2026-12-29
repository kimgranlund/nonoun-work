---
id: T-1444
issue: 885
title: "repository: run the release checks on Linux before 1.0.97"
type: spike           # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
We know before the release of 1.0.97 which release checks fail on Linux and why.

## Question
Which jobs of the release check fail on Linux on the current `main`, and is each one a fault of a plugin, of a test or of the computer?

## Context
Two tests passed on a Mac and failed on GitHub's Linux on 29 December: `google-analytics` (T-1442) and `release-check-local` (T-1406). Only the GitHub run showed it, and for 1.0.96 that was after the release. The checks of `.github/workflows/release-check.yml` can run in a Linux session without GitHub: `scripts/release-check-local.py` runs the same two checks. The second batch of pull requests must be merged first. A comment in #824 says when.

## Acceptance criteria
- [ ] 1. A comment on this issue names the commit, the distribution, and the versions of Python, Node and git, and which of them differ from the workflow.
- [ ] 2. It names every job that failed, with its first failing line and one of three causes: plugin, test or computer. The cause is shown by a second run of that job alone.
- [ ] 3. It names every job that did not run and the reason.
- [ ] 4. A test that only fits a Mac is repaired in a pull request that has its own changelog entry. A fault in a plugin is reported here, and not repaired.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Do not start a workflow on GitHub.
- Files: `scripts/release-check-local.py`
- Shared: `changelog.d/**`
