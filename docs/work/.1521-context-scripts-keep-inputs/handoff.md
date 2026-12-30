---
id: T-1521
issue: 1032
title: "context: two scripts never write over the file they read"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A report or a new question set never replaces its source.

## Intent
- Do: compare the target with every input before anything is written, in both scripts.
- Non-goals: a change of the output, the scoring or the log format.
- Done when: the criteria below hold.

## Context
Found by codex and replayed by nonoun-author on a Mac on 2026-12-30: `unclassified_report.py` with its log as `--out` exits 0 and replaces the events with a report. `compile_questions.py` with its vocabulary as `--out` exits 0 and replaces the terms.

## Acceptance criteria
- [ ] 1. `classify-and-resolve`: a target that is a log (the first or a later one), the pipeline or the vocabulary is refused before writing, with the name of the file. The input keeps every byte.
- [ ] 2. `decision-questions`: the same for the vocabulary, the template and the optional run.
- [ ] 3. A hard link, a symbolic link and another spelling of the same path are refused too. A case holds each.
- [ ] 4. A separate target gives the same bytes as the output on the screen.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/context/skills/classify-and-resolve/scripts/unclassified_report.py`, `plugins/context/skills/classify-and-resolve/tests/**`, `plugins/context/skills/decision-questions/scripts/compile_questions.py`, `plugins/context/skills/decision-questions/tests/**`
- Shared: `plugins/context/changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1521: Both scripts now refuse to write over a file they read, also through a link. The joined batch of 21 passed 172 selected checks and 89 checks of the design gate on the Mac. Commit 875bf9cbdaa177e2a3d9a0d58a6b755376411b50 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
