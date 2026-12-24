---
id: T-0000
title: ""
type: bug             # feature | bug | chore | spike | idea
status: proposed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: YYYY-MM-DD
---

## Goal
The bug is fixed and a test that failed before the fix passes after it.

## Repro
1. Exact command or steps, from a clean checkout.

## Expected

## Actual
Paste the output or error verbatim.

## Context
Where it was found (file:line, story id, session). Suspected cause, marked as a guess.

## Constraints
The failing test lands before or with the fix, never after.
- Files:
- Shared:
- In `Files:` list the files this ticket changes, or the smallest folder, never a whole plugin; in `Shared:` the files it only adds to, such as a changelog folder. Use backticks and paths from the repository root. The writer releases what it will not change once it has read the code, claims a further file before it edits it, and stops when that claim is refused.
