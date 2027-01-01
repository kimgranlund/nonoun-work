---
id: T-1634
issue: 1272
title: "sdlc: a report on where an owner can give an answer that no agent can forge"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
Kim can decide where an answer that counts for every session is given.

## Intent
- Do: Write a report that compares the places for such an answer and tries each that can be tried without cost.
- Non-goals: Building it; any way for an agent to approve for the owner; a change to how a session treats a yes that another agent passes on.
- Done when: the criteria below hold.

## Context
#1238 has the request. An owner answers in one session, and another session needs that answer. A yes passed on by an agent is only a claim, so the owner types it again. The open question is which place no agent can write in the owner's name. Agents often use the owner's GitHub account, run as the owner's user on the same machine, and can write any file there. What exists today: `sdlc:ask` and its `waits` command, `messages.py` with its forms, `fleet_status.py`.

## Acceptance criteria
- [ ] 1. At least these places are compared: a GitHub comment, a GitHub reaction or review by a second account, a protected GitHub environment, a commit signed with a key that asks for a touch, a file with a passphrase or a hardware key, a prompt of the host itself, and today's way. For each: who can write it in the owner's name, what it takes to forge it, what the owner must do each time and once, and whether it works in a cloud session.
- [ ] 2. Each claim about a product links its own documentation or a trial that the report shows. What could not be tried is marked as such.
- [ ] 3. For two forgeries the report shows the trial or why it cannot be tried: another agent on the same machine, and an agent with the owner's GitHub login.
- [ ] 4. It shows how an answer is bound to the exact question and version, and what happens when the version changes.
- [ ] 5. It ends with one recommendation, its weak points, the smallest first step, and at most three questions for Kim with two to four answers each.
- [ ] 6. At most 200 lines, in plain language, listed in the index of the reports.

## Constraints
- Files: `docs/reports/2026-12-31-where-an-owner-answers-once.md`
- Shared: `docs/reports/**`, `docs/INDEX.md`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1634: Read in full. Two additions while joining: GitHub's terms allow one free machine account beside a personal one, and the report has its line in the index. Commit c7a96a0cf51205cac44e59ba3febc05d0027248c is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
