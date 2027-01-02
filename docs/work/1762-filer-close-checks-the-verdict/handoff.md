---
id: T-1762
issue: 1531
title: "sdlc: a ticket whose check failed cannot be closed through the filer either"
type: bug             # feature | bug | chore | spike | idea
status: ready     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-02
---

## Goal
A ticket is done only when its check passed, whichever way it is closed.

## Intent
- Do: Let `tickets.py close --filer` apply the same verdict gate as the plain `close`. Let the evidence view of the report also name the closing of tickets in plain folders.
- Non-goals: A new way around the gate; changing how a ticket without a build is closed; rewriting closed tickets.
- Done when: the criteria below hold.

## Context
The trial of T-1754 (#1507) found both. With a failed verifier and a filer file without warnings, `tickets.py --root .sdlc close <slug> --filer --dry-run` and the real close returned 0, and the ticket became done. The plain `close --dry-run` returned 1. After a close, `report.py render tasks --evidence` showed no line for it in a plain ticket folder, but did in numbered ones. #1522 already warns in the guides. Base on #1522 until it is in main, and take the warning out again when the gate does the work. Put one short entry under "Change list entry" in the pull request when the guidance file of the plugin is outside your files. Name the exact command of a new test in the pull request when its list stands outside your files, and the maintainer adds it when joining.

## Acceptance criteria
- [ ] 1. With a failed or missing verdict for a built ticket, `close --filer` and its dry run stop with the reason that the plain close gives, and nothing changes.
- [ ] 2. The ways past the gate that the plain close has (`--reason`, citations) work the same with `--filer`, and a ticket without a build closes as before.
- [ ] 3. A test is red on the program of today for the real close and for the dry run.
- [ ] 4. The evidence view names a closed ticket of a plain folder once, with its time, also when an earlier report moved the window.
- [ ] 5. The guides no longer ask for the extra dry run.

## Constraints
- Files: `plugins/sdlc/scripts/tickets.py`, `plugins/sdlc/scripts/tickets_tests/**`, `plugins/sdlc/scripts/report.py`, `plugins/sdlc/skills/file/SKILL.md`, `plugins/sdlc/skills/report/references/views.md`
- Shared: `changelog.d/**`
