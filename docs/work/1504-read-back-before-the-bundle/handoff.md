---
id: T-1504
issue: 1005
title: "repository: reading a release back says what is still missing"
type: bug             # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
claimed_by: codex 2026-12-30
---

## Goal
Someone who reads a release back too early learns which step is still open, and sees the parts that are already right.

## Intent
- Do: the messages of `scripts/read-release-back.py`.
- Non-goals: attaching the file, a change of what counts as a good release.
- Done when: the criteria below hold.

## Context
After the tag v1.0.98 was pushed, `python3 scripts/read-release-back.py v1.0.98` printed "release not found" and the raw text of a failed `gh release download` command. The versions and catalogs were already right, but it did not say so. The missing step was `node scripts/worksheet-bundle.mjs attach v1.0.98`.

## Acceptance criteria
- [ ] 1. Without the attached file the script prints the result for the versions and the catalogs, then one line that names the missing step with its whole command, and exits with a code other than 0.
- [ ] 2. A tag that does not exist, no network and no sign-in each give one line that says so, without a Python command list.
- [ ] 3. A case for each with a stand-in for `gh`. Without the change they are red.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `scripts/read-release-back.py`, `scripts/test_read_release_back.py`
- Shared: `changelog.d/**`
