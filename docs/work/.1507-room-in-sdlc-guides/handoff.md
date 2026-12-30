---
id: T-1507
issue: 1012
title: "sdlc: two guides that are full get room for the next rule"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
The next rule for tickets or handoffs fits, and nobody has to cut other text in a hurry.

## Intent
- Do: `handoff-format` (3 characters left) and `ticket` (14 left).
- Non-goals: a new rule, a changed rule, a higher limit.
- Done when: the criteria below hold.

## Context
In the batch after 1.0.98 one new table row made the `ticket` guide 283 characters too long. The factory had to shorten other rows during the join. Earlier, two guides lost rules when they were shortened. Build on the branch of #998 with the repair that comes to `main` with the batch.

## Acceptance criteria
- [ ] 1. Each of these files has at least 500 characters below its limit. The report gives the size before and after.
- [ ] 2. The report has a list of every rule, command, limit and exception that left the main file, with its new place. Nothing is dropped and no meaning changes. A sentence that only repeats another may go, and the list names both.
- [ ] 3. What a reader needs for the usual case stays in the main file. Each moved part has a link that says when to read it, and none lies more than one step away.
- [ ] 4. Every text that a check or another file looks for is still found: the checks of the changed files pass, and `python3 scripts/check-packaging.py` too.
- [ ] 5. A made-up task for each guide, solved once with the old and once with the new text, leads to the same steps.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/skills/handoff-format/**`, `plugins/sdlc/skills/ticket/**`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1507: The two full guides have room again and no rule was lost. The joined batch passed all 169 selected checks on the Mac. Commit e1f84df6d19f0c093ee112059bd33885939a113e is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
