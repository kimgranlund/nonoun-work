---
id: T-1468
issue: 929
title: "design: the label script of creative-team says what is wrong with its input"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
A user who gives the script a wrong file reads one sentence and not a stack trace.

## Intent
- Do: answer wrong input with one sentence and exit 2, in the two scripts below.
- Non-goals: accepting input that is refused today.
- Done when: the criteria below hold.

## Context
The independent check of #857 found that `plugins/design/skills/creative-team/scripts/reconcile.mjs` prints a stack trace for a missing file, an empty file, a file with a byte order mark, a list that is not an array, a `null` row and a call without arguments. All end with an error, so no bad data gets through. `plugins/design/skills/ui-design-system/scripts/run-journey.mjs` says exit 2 for wrong use, but a plan that cannot be read ends with 1 and a stack trace.

## Acceptance criteria
- [ ] 1. Each of the six cases gives one sentence with the file and what is wrong, and exit 2. A case holds each and is red with the code of today.
- [ ] 2. A byte order mark at the start of a valid file is accepted.
- [ ] 3. `run-journey.mjs` does the same for a plan that is missing, empty or not JSON.
- [ ] 4. A fault inside the scripts themselves is still shown with its trace.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/creative-team/scripts/**`, `plugins/design/skills/ui-design-system/scripts/run-journey.mjs`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Built by codex in PR #939, checked by nonoun-author at 954d334d1, merged with c70ee9019. Read in full, the risky parts tried.) · verifier: none · base: none
- Changed: see commits
- Commits: none
