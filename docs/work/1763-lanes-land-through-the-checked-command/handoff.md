---
id: T-1763
issue: 1537
title: "sdlc: the ticket guide lands a lane through the command that checks it"
type: bug             # feature | bug | chore | spike | idea
status: ready     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-02
---

## Goal
A reader who follows the ticket guide cannot bring a branch to main around the checks.

## Intent
- Do: Let the closing section of the ticket procedures name `lanes.py finish` for a lane, `fanout.py land` for a fanout lane, and say what each one closes by itself. A plain merge stays only for a branch without a lane, with the checks that the reader then does by hand.
- Non-goals: A change of a program; a new route; rewriting the worktree reference.
- Done when: the criteria below hold.

## Context
The review of T-1748 (#1501) found it, and the sentence is older than 1.0.103. `skills/ticket/references/procedures.md` opens a solo lane and later says to merge any branch that is no fanout lane, then to close the ticket apart. `agents/factory.md` and `references/worktrees.md` use `lanes.py finish`, which checks the claims, the reviewed commit and the merge. In a trial `finish` stopped on a file that the ticket had not claimed. Base on #1522 until it is in main, because it changes the same section. Put one short entry under "Change list entry" in the pull request when the guidance file of the plugin is outside your files. Name the exact command of a new test in the pull request when its list stands outside your files, and the maintainer adds it when joining.

## Acceptance criteria
- [ ] 1. A walk from a new ticket over a solo lane to the closed ticket, in a throwaway project, uses only commands of the guide and lands through `lanes.py finish`.
- [ ] 2. The same walk with an unclaimed file stops before main moves, and the guide says what to do then.
- [ ] 3. The guide says which of the routes already closes the ticket, so nobody closes twice.
- [ ] 4. The procedures, `agents/factory.md`, the fanout guide and the worktree reference name the same command for the same kind of branch.

## Constraints
- Files: `plugins/sdlc/skills/ticket/references/procedures.md`, `plugins/sdlc/skills/ticket/SKILL.md`, `plugins/sdlc/skills/fanout/SKILL.md`
- Shared: `changelog.d/**`
