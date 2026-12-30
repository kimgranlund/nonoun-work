---
id: T-1514
issue: 1020
title: "repository: one command files several tickets from a data file"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
Several tickets are filed, pushed and labeled in one step, and a stopped run can go on.

## Intent
- Do: a script `scripts/file-tickets.py` that reads a JSON file and uses `tickets.py`.
- Non-goals: a new form of ticket, writing the text of a ticket.
- Done when: the criteria below hold.

## Context
The factory has filed more than 60 tickets for Codex with a new script each time: create the ticket, write the text, push it to GitHub, set the labels, check the documents, commit. Labels were wrong several times, with `next:claude` beside `next:codex`.

## Acceptance criteria
- [ ] 1. The data file has for each ticket: type, short name, title, size, owner (`codex` or `claude`), goal, what to do, what not, context, criteria, files and shared files. `--example` prints one. A missing or unknown field is refused before anything is written.
- [ ] 2. Without `--go` it shows the tickets it would file, checks each with `steps.py lint` and `docs_check.py` in a scratch copy, and names files that an open ticket of the other side also names.
- [ ] 3. With `--go` it files them, sets exactly one `agent:` and one `next:` label, and prints the numbers of ticket and issue.
- [ ] 4. After an interrupt the same command goes on and files no ticket twice. A case stops it after each step.
- [ ] 5. It makes no commit and no push. The last line names the command for that.
- [ ] 6. The cases use a scratch repository and a stand-in for `gh`.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `scripts/file-tickets.py`, `scripts/test_file_tickets.py`, `plugins/sdlc/scripts/check.sh` (one job)
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1514: One command files several tickets from a data file, and it can go on after a stop. The joined batch of 21 passed 172 selected checks and 89 checks of the design gate on the Mac. Commit 3d9fb414e20a95334bec6d21c4e2b76afe05ed0a is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
