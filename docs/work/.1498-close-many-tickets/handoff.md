---
id: T-1498
issue: 995
title: "sdlc: several tickets are closed in one go"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
Closing the tickets of a merged batch takes one command and seconds, not one slow command for each.

## Intent
- Do: `tickets.py close` takes several tickets with a reason for each, and does the shared work once.
- Non-goals: a change of what a close checks or writes for one ticket, a close without a reason or a verdict.
- Done when: the criteria below hold.

## Context
After the merge for 1.0.98, 27 tickets were closed one after the other. On a loaded machine this took about ten seconds and more for each, together with the comments about 14 minutes. Each close loads all tickets, writes the roadmap and asks GitHub.

## Acceptance criteria
- [ ] 1. One command closes several tickets, each with its own reason, from a file or from standard input. The result for each ticket is the same as with single closes: a case compares the files.
- [ ] 2. The roadmap is written once. A measurement with 25 tickets in a scratch repository shows the time before and after.
- [ ] 3. When one ticket cannot be closed, the others are, the line names it with the reason, and the exit code says so.
- [ ] 4. A stop in the middle leaves no ticket half closed. The same command again closes the rest and changes nothing at the finished ones.
- [ ] 5. `--dry-run` shows the plan and writes nothing. The two stores, files and GitHub, are both covered with a stand-in for `gh`.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/tickets.py`, `plugins/sdlc/skills/ticket/SKILL.md`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1498: Read at this commit, no finding. The joined checks of all 20 changes passed: 168 jobs, the design gate and the browser checks of the changed skills. The factory shortened the guide in the join, because it was over its size limit. Commit d77d58de802e114562de7635fc72e33275efdd63 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
