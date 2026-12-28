---
id: T-1387
issue: 767
title: "sdlc: /ask shows one list of everything that waits for the person"
type: feature        # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-27
branch: lane/T-1387-t1387
worktree: .worktrees/T-1387-t1387
---

## Goal
/ask shows one list of everything that waits for the person.

## Intent
- Do: one list of open questions, approvals and finished checks, in `/sdlc:ask` and in what the factory reports.
- Non-goals: notifications; a web page; answering for the person.
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/skill-improvements.md`, accepted on 2026-12-27. Source: #708. Wanted first by 3 of 9 and second by 2, and the person's time was called the scarcest part. Today `ask` collects questions and asks them in rounds. Missing: landings that wait for a yes, what waits for others, and what a yes does not cover. In one project seven questions were answered in one sitting, three of them for a release four steps away.

## Acceptance criteria
- [ ] 1. The list has two parts: waits for you, and waits for others with the day to look again. Each row holds the question, the evidence, a recommendation and what a yes does not cover.
- [ ] 2. Sources are named: tickets, landings that stopped for approval, open questions in handoffs, and issues of the repository when `gh` is there. A source that could not be read is printed as such.
- [ ] 3. An approval names the exact version it is for. When the version changed since, the row says so and the old yes is not used.
- [ ] 4. Answers are written back where the question stands, with the exact question and answer. A large list never offers one yes for everything.
- [ ] 5. It works in a project without tickets, from the conversation and the notes.
- [ ] 6. A read-only command prints the rows that come from files, with tests for each source, a stale approval and an unreadable source, each red alone.

## Constraints
- The skill works beside what a project already has: it reads the project's own list or check where there is one, and it says what it did not look at.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/skills/ask/**`, `plugins/sdlc/scripts/tickets.py`, `plugins/sdlc/scripts/task_paths.py`
- Shared: `changelog.d/**`, `plugins/sdlc/AGENTS.md`, `docs/references/sdlc-internals.md`
