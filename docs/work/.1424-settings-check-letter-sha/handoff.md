---
id: T-1424
issue: 815
title: "sdlc: settings_check turns red when a random commit id has no digit"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-28
---

## Goal
`settings_check.py` gives the same result whatever commit ids a run makes.

## Repro
1. Run the `settings_check` job until a test repository gets a short commit id of letters only, such as `dadeeca`.

## Expected
Both outputs hide the commit id and compare equal.

## Actual
The job is red: one output shows `dadeeca`, the other `<sha>`. Seen once, on 28 December 2026, in the full check of T-1389.

## Context
`settings_check.py` hides an id only when it holds a digit, so that words of the letters a to f stay visible. About 1 of 1,000 short ids has no digit, and one full run makes many.

## Acceptance criteria
- [ ] 1. An id of letters only is hidden where git or a script prints an id, and an ordinary word of the letters a to f stays visible. A test holds both and is red without the fix.
- [ ] 2. Real differences between the two outputs still turn the job red.

## Constraints
The failing test lands before or with the fix, never after.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/settings_check.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Pull request #827, commit df6970bc9, passed the independent check named there, and is on main in b70f5e2ce. The merged tree passed 134 fast and 29 design checks.) · verifier: none · base: none
- Changed: see commits
- Commits: none
