---
id: T-0000
title: ""
type: chore           # feature | bug | chore | spike | idea
status: proposed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: YYYY-MM-DD
---

## Goal
One or two sentences: the outcome, not the method.

## Intent
- Do:
- Non-goals:
- Done when:
- If Do needs more steps than this level allows (L1-L2 3, L3 6, L4 10, L5 15), file two tickets.

## Context
Decisions made, paths, links. Everything a clean-context agent needs; it sees nothing else.

## Constraints
What must not change. "None" if none.
- Files:
- Shared:
- In `Files:` list the files this ticket changes, or the smallest folder, never a whole plugin; in `Shared:` the files it only adds to, such as a changelog folder. Use backticks and paths from the repository root. The writer releases what it will not change once it has read the code, claims a further file before it edits it, and stops when that claim is refused.
