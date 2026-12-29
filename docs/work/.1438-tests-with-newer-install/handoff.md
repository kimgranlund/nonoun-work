---
id: T-1438
issue: 873
title: "sdlc: the ticket_issues tests pass beside a newer installed version"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
---

## Goal
The `ticket_issues` tests give the same result whatever version of sdlc is installed on the computer.

## Intent
- Do: the tests look at a plugin folder of their own instead of the installed one.
- Non-goals: a change to the warning itself or to `plugin_min.py`.
- Done when: the criteria below hold.

## Context
On 2026-12-29 two cases of `plugins/sdlc/scripts/ticket_issues.py`, `cloud-refuse` and `source-check`, were red on a branch of version 1.24.0. The installed plugin was 1.25.0, so every call first printed "sdlc 1.24.0 in use; 1.25.0 installed", and the cases compare the start of that output. This happens to every older branch after a release. `plugin_min.py` reads the folder from `SDLC_PLUGIN_CACHE`.

## Acceptance criteria
- [ ] 1. With a newer version in the folder of installed plugins, all cases pass. A test plants such a folder, and it is red without the change.
- [ ] 2. With no installed plugin and with the same version the result is the same.
- [ ] 3. The other tests that start `tickets.py` and compare its output were looked at. The report lists each with yes or no, and names what needs a ticket.
- [ ] 4. No test reads or writes the real plugin folder of the user.

## Constraints
- Start from the commit of T-1412 (#835), which splits the same file into parts, and say so in the hand over.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/ticket_issues.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Built by codex in PR #876, checked by nonoun-author at 0cffdc6bd, merged with 5e95ab854. All seven parts pass here beside a newer installed version.) · verifier: none · base: none
- Changed: see commits
- Commits: none
