---
id: T-1573
issue: 1143
title: "sdlc: a landing can keep the notes of a check on this machine"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
Private details from a check do not reach a public repository by accident.

## Intent
- Do: Add an option to `lanes.py finish` that keeps the verifier's notes out of the tracked notes file.
- Non-goals: Finding private text by itself; a change to the default; a change to what the verifier writes.
- Done when: the criteria below hold.

## Context
When a ticket closes, the notes of its check are copied into the tracked notes file, and `finish --backup` pushes main at once. A ticket whose trial ran on a private project can have details of that project in those notes. Today the maintainer has to land without `--backup`, edit the notes by hand and push.

## Acceptance criteria
- [ ] 1. `lanes.py finish <lane> --private-notes` closes the ticket as before, but writes the notes only to the ignored run records. It says how many notes stayed there and in which file.
- [ ] 2. The tracked notes file and the ticket's `## Outcome` then hold no line of those notes, also when `--backup` pushes in the same run. The outcome says that private notes were kept.
- [ ] 3. Without the option nothing changes, shown by the existing cases.
- [ ] 4. A landing that broke off and is continued remembers the option.
- [ ] 5. `plugins/sdlc/references/worktrees.md` names the option in one sentence. For each new rule a case is red without it.

## Constraints
- Files: `plugins/sdlc/scripts/lanes.py`, `plugins/sdlc/scripts/lane_landing.py`, `plugins/sdlc/scripts/tickets.py`, `plugins/sdlc/references/worktrees.md`
- Shared: `changelog.d/**`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1573: Private notes stay out of the public outcome when the caller asks for it. Green in 178 jobs and 27 design checks. Commit 4ac1751c528724240517b6286456b4467c9620dc is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
