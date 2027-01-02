---
id: T-1754
issue: 1507
title: "journey: an empty project gets sdlc, a ticket, a change and a report"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-02
---

## Goal
Someone who installs sdlc today closes the first ticket without help.

## Intent
- Do: Start with a made-up shop without sdlc. Go through onboard, ticket, build, verify, file and report, and write down each handover.
- Non-goals: A new guide; the long way with a planner; paid calls.
- Done when: the criteria below hold.

## Context
The guides were tried one at a time. Here the question is whether the result of one is what the next one needs. Use programs in place of agents, so that it costs nothing. Work in a temporary folder. Put one short entry under "Change list entry" in the pull request when the guidance file of the plugin is outside your files. Name the exact command of a new test in the pull request when its list stands outside your files, and the maintainer adds it when joining. Files that a generator of this repository writes are in scope when your change makes them stale.

## Acceptance criteria
- [ ] 1. The pull request lists each handover from one guide to the next: what was handed on, what was missing, and what you had to guess.
- [ ] 2. Nothing was asked twice, and no decision of an earlier step got lost or was changed without a word.
- [ ] 3. Small faults in the named files are repaired. Larger ones are described, and the maintainer files them.
- [ ] 4. A second run by a fresh session reaches the end. What it still had to guess is listed.
- [ ] 5. No `SKILL.md` is longer than before, or the pull request says what the added lines prevent.
- [ ] 6. After the journey the folder holds the closed ticket with its outcome, the report names it, and no leftover of a role stays behind.

## Constraints
- Files: `plugins/sdlc/skills/onboard/**`, `plugins/sdlc/skills/ticket/**`, `plugins/sdlc/skills/build/**`, `plugins/sdlc/skills/verify/**`, `plugins/sdlc/skills/file/**`, `plugins/sdlc/skills/report/**`
- Shared: `changelog.d/**`

## Outcome

2027-01-02 · lane: full L3 · verdict: closed by reason (T-1754: The filing guide checks the verdict before closing and records changes before the first commit. Joined with the newer ticket guide on main. Commit e1de29cf077b21723dd1a5e30a97b3209de03c04 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
