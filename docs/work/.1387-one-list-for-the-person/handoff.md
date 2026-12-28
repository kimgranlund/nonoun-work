---
id: T-1387
issue: 767
title: "sdlc: /ask shows one list of everything that waits for the person"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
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

## Outcome

2026-12-28 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 2479253f63de
- Changed: see commits
- Commits: 9a774e8 T-1387: sdlc: /ask shows one list of everything that waits for the person; 6dd17df T-1387: blocks and spaces read as before, narrower permissions; 31417fe T-1387: a case for every rule, git variables dropped at the start; 2ec8d25 T-1387: /ask shows one list of everything that waits for the person; 333a749 T-1387: record lane T-1387-t1387
- Check: 1 two parts (waits for you; waits for others with the day to look again), each row with question, e...: pass
- Check: 2 sources named; a source that could not be read is printed as such: pass
- Check: 3 an approval names the exact version; a changed version is said and the old yes is not used: pass
- Check: 4 answers written back with the exact question and answer; no one yes for everything: pass
- Check: 5 works in a project without tickets, from the conversation and the notes: pass
- Check: 6 a read-only command prints the file rows, with tests for each source, a stale approval and an unr...: pass
- Deviation: loosened check approved: kim: "Advisor decides" (27 Dec) and "Yes, and for the others too" (27 Dec): the same yes counts for every ticket up to 1.0.96 that is finished and only needs its check. advisor review of 6dd17df85: the two added allowed-tools entries (git rev-parse --verify, git hash-object -- ) only read. rev-parse has no writing mode. After "--" hash-object takes paths only: it refused -w and --stdin-paths and wrote no object in a trial. They are no wider than the git log and ls entries already on that line, and the skill needs them to name the version a yes is for. The other line is the time budget record, 125 of 120 minutes.: plugins/sdlc/skills/ask/SKILL.md: `allowed-tools` adds `Bash(git rev-parse --verify:*)` and `Bash(git hash-object -- :*)`, so those commands no longer ask for permission under this skill.
- Deviation: loosened check approved: kim: "Advisor decides" (27 Dec) and "Yes, and for the others too" (27 Dec): the same yes counts for every ticket up to 1.0.96 that is finished and only needs its check. advisor review of 6dd17df85: the two added allowed-tools entries (git rev-parse --verify, git hash-object -- ) only read. rev-parse has no writing mode. After "--" hash-object takes paths only: it refused -w and --stdin-paths and wrote no object in a trial. They are no wider than the git log and ls entries already on that line, and the skill needs them to name the version a yes is for. The other line is the time budget record, 125 of 120 minutes.: docs/work/1387-one-list-for-the-person/skips.md: a `time budget approved` line raises the ticket's time budget, so 120m no longer stops it at 125m.
- Follow-up: fix-now: plugins/sdlc/scripts/task_paths.py:198, a code fence that opens on... -> notes.md
- Follow-up: decide: plugins/sdlc/skills/ask/SKILL.md:98, the Intent says the list is... -> notes.md
- Follow-up: note: plugins/sdlc/skills/ask/SKILL.md:5, whether Bashgit hash-object... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/task_paths.py:337, a ticket with no branch is... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/task_paths.py:361, a ## Deferred heading with... -> notes.md
