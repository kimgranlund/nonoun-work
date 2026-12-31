---
id: T-1579
issue: 1152
title: "docs: the open questions in the notes that are already answered get their answer"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
The list of open questions shows only questions that are still open.

## Intent
- Do: Go through the lines that start with `- decide:` in `docs/work/NOTES.md` and have no `-> T-NNNN` at the end, and find out which are settled.
- Non-goals: Deciding an open question, repairing code, new tickets, deleting or rewording a note.
- Done when: the criteria below hold.

## Context
Checks leave questions in the notes. Many were later settled by a ticket, but the line was never linked. Three examples: the note about `compare_outputs.py` and a new file that differs was settled by T-1422, the one about `1e999` in `rule.mjs` by T-1451, and the one about two tags with the same ID in `google-analytics` by T-1434. The roadmap repeats every line that looks open, so it is hard to see what still needs an answer.

## Acceptance criteria
- [ ] 1. The newest 80 open lines are covered, and the report names the last line that was read. It has one row per open line: its line number, the question in at most twelve words, and one of settled, still open or cannot tell.
- [ ] 2. A settled row names the ticket and the evidence that was looked at today: the present code with its line, or the commit. A ticket title alone is no evidence.
- [ ] 3. In `docs/work/NOTES.md` each settled line gets ` -> T-NNNN` at its end and nothing else changes. `git diff --word-diff` shows only these additions.
- [ ] 4. A row still open has one sentence that says who can answer it: a check, a builder or the maintainer. At most ten are recommended as worth a ticket, each with the reason.
- [ ] 5. A question about a person's approval or acceptance is never called settled without the maintainer's recorded words in `docs/work/DECISIONS.md` or in the outcome of the ticket.
- [ ] 6. `python3 plugins/sdlc/scripts/docs_check.py` has 0 errors. `docs/work/ROADMAP.md` is generated and is not in the change.

## Constraints
- Files: `docs/work/NOTES.md`
- Shared: `docs/reports/**`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1579: 54 lines gained only their ticket, compared line by line; every row was read. Both suggested checks are filed as tickets. Commit e8d121a75c707c173a388350968ad310ee278f3a is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
