---
id: T-1751
issue: 1504
title: "review: all seven plugins are installed and opened in a real Codex"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-02
---

## Goal
Someone who uses Codex and not Claude gets working plugins.

## Intent
- Do: Install the seven plugins from this repository in a fresh Codex, the way the README says, and open one guide and one command of each.
- Non-goals: Calls that cost money beyond your own session; a change to your own settings that you do not put back; publishing.
- Done when: the criteria below hold.

## Context
The tests check the files for Codex, and nobody has walked the way of a new user there since the guides changed. You are a real Codex, so you can see what a test cannot: whether a guide is offered at the right question and whether its paths lead somewhere. Put one short entry under "Change list entry" in the pull request when the guidance file of the plugin is outside your files. Name the exact command of a new test in the pull request when its list stands outside your files, and the maintainer adds it when joining.

## Acceptance criteria
- [ ] 1. The report lists each step of the README with what happened, for a fresh home folder.
- [ ] 2. For each of the seven plugins: is it listed, does one guide open, does one command run, do the links of the guide lead to files.
- [ ] 3. Each place that only works in Claude Code is named, and whether the text says so.
- [ ] 4. A fault in the README or in a file for Codex is repaired when it is small. Otherwise the report describes it.
- [ ] 5. Your own settings are the same as before, shown by a checksum.

## Constraints
- Files: `README.md`, `docs/reports/**`, `plugins/*/.codex-plugin/**`
- Shared: `changelog.d/**`

## Outcome

2027-01-02 · lane: full L2 · verdict: closed by reason (T-1751: The report was read. The README now gives names that load each guide in Codex. Commit fdc43a14534ab8d235b3d596bc41dbd37ad7938a is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
