---
id: T-1632
issue: 1270
title: "dev-tools: app-as-cli says what two trials with a cloud agent showed"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A person who opens an app to an agent in the cloud avoids what went wrong in two trials.

## Intent
- Do: Bring the part about agents in the cloud in `references/the-doors.md` up to the 15 points of #1237, and let the audit ask for four of them.
- Non-goals: A plugin that holds the outside skills of several apps; the choice card of #1236; a change to the code of the example beyond what a test of a new audit question needs.
- Done when: the criteria below hold.

## Context
#1237 lists the 15 points with what each rests on: one agent, two public apps, one or two runs each. Points 7, 8 and 9 were seen once. Point 15 is an idea with one trial of the card itself. Say that in the text, so that nobody takes them for more. The text of the issue is the source; do not add findings of your own to it.

## Acceptance criteria
- [ ] 1. `the-doors.md` holds all 15 points, short, each in one place, with what was tried and what was not. The pull request maps each point to its line.
- [ ] 2. The sentence that there was one trial only is replaced by both trials with their dates.
- [ ] 3. The audit of the skill asks for the points 5 (`llms.txt` as one front page), 9 (the check says what it does not cover), 11 (output is safe before a developer finishes it) and 14 (a returned file never replaces newer work without a question). Each question can be answered from files of the app, and says what a pass looks like.
- [ ] 4. The audit is tried on the example in the skill and the pull request shows the four answers.
- [ ] 5. `SKILL.md` stays within its length limit and its description does not change.

## Constraints
- Files: `plugins/dev-tools/skills/app-as-cli/**`
- Shared: `changelog.d/**`, `plugins/dev-tools/AGENTS.md`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1632: Read in full and checked together with six other pull requests in the long check on the Mac. Commit c0529f1a46205c51afc9441b07a8c6b2fe01a767 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
