---
id: T-1405
issue: 796
title: "sdlc: /sdlc:ask misses a question after a code fence that starts on a list line"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-28
---

## Goal
`/sdlc:ask` finds a question that stands after a code fence which starts on a list line.

## Repro
1. A handoff with a list item that opens a fence on the same line (three backticks right after the dash), code, a closing fence, and then `- decide: keep both?`.
2. Run the sweep of `task_paths.py` on it.

## Expected
The question is listed.

## Actual
Not run as a command here. Found by reading during the check of T-1387: `bullets` removes a fence only when it starts its line, so the closing fence is read as an opening one, and everything up to the next fence is dropped without a word.

## Context
`plugins/sdlc/scripts/task_paths.py:201` (`bullets`).

## Acceptance criteria
- [ ] 1. The file from the repro lists the question. The case fails before the fix.
- [ ] 2. A `decide:` line inside such a fence is still not listed.
- [ ] 3. A fence that is never closed does not hide the rest of the file without a line that says so.

## Constraints
- Files: `plugins/sdlc/scripts/task_paths.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Pull request #829, commit 95877cd18, passed the independent check named there, and is on main in b70f5e2ce. The merged tree passed 134 fast and 29 design checks.) · verifier: none · base: none
- Changed: see commits
- Commits: none
