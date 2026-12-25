---
id: T-1306
issue: 679
title: "sdlc: finish with and without a ticket is one landing path"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1305]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-23
claimed_by: nonoun-author 2026-12-24
branch: lane/T-1306-t1306
worktree: ../nonoun-work.wt/T-1306-t1306
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A landing rule is written once and holds for `lanes.py finish` with and without a ticket.

## Context
The plan and its numbers: `docs/planning/sdlc/landing-refactor.md`.

`finish_steps` and `finish_ticketless` each do their own checks, merge and gate. The maintainer decided on 2026-12-23 to join these two and to leave the `fanout.py` commands as they are.

Since T-1305 both functions live in `plugins/sdlc/scripts/lane_landing.py`, with the checks they share in part: `main_checks`, `gate_stop`, `loosened_stop`, `claims_stop`, `nothing_left`, `red_gate`. Three facts to keep:
- `finish` ends with the scripts it started with: `main` in `lanes.py` imports `messages` and `ticket_issues` before it, and the cases `replaced`, `LATE-MESSAGES` and `LATE-ISSUES` hold that. A step list must not load a script late.
- `gate_receipt.py` puts its own folder first in the import path, which is why `lanes.py` imports `lane_landing` last.
- `lanes_tests/` replaces names through `replace(mod, name=value)`, which reaches every `lane_*.py` module.

## Acceptance criteria
- [ ] 1. The report starts with a table of every rule in both paths on the base: which path has it, and whether the other lacks it on purpose. It is kept in `docs/references/sdlc-internals.md`.
- [ ] 2. Both forms run through one ordered list of rules. A rule for one form only says so at its place in the list, with the reason.
- [ ] 3. No rule is lost: every selftest case of both forms passes unchanged. A rule that one form lacked by accident is listed in the report and not added here. A planted fault marks a line of the code by its text: where two copies of a line become one, both faults stay and point at the one line, and the report lists each fault whose text changed. None is dropped.
- [ ] 4. The printed lines and exit codes of both forms stay as they are, or each change is listed in the report with its reason.
- [ ] 5. A case adds a made-up rule to the list and sees it stop both forms.
- [ ] 6. A landing that was interrupted after each step can be started again in both forms, as before.
- [ ] 7. The commands and flags of `fanout.py` do not change, and its full selftest passes.

## Constraints
- Starts after T-1305 has landed.
- No GitHub writes, no CI, no paid calls, no installs.
- Files: `plugins/sdlc/scripts/lanes.py`, `plugins/sdlc/scripts/lane_*.py`, `plugins/sdlc/scripts/lanes_tests/**`
- Shared: `changelog.d/**`, `docs/references/sdlc-internals.md`, `plugins/sdlc/references/worktrees.md`, `plugins/sdlc/AGENTS.md`

## Outcome

2026-12-24 · lane: solo L3 · verdict: closed by reason (delivered by the solo agent (level L3); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 08f3506ac507
- Changed: see commits
- Commits: 5b8f156 T-1306: finish with and without a ticket walks one list of rules; 2741d07 T-1306: record lane T-1306-t1306
- Check: 1 Table of every rule of both base paths, with which path has it and whether the lack is on purpose...: pass
- Check: 2 Both forms run through one ordered list, and a one-form rule says so with the reason: pass
- Check: 3 No rule is lost, existing cases pass unchanged, no planted fault is dropped: pass
- Check: 4 Printed lines and exit codes stay as they are: pass
- Check: 5 A case adds a made-up rule and sees it stop both forms: pass
- Check: 6 An interrupted landing can be started again in both forms: pass
- Check: 7 `fanout.py` commands and flags do not change and its full selftest passes: pass
- Follow-up: decide: docs/references/sdlc-internals.md:189 the table records six rules... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/lane_landing.py:301 run.merged is not set in... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/lane_landing.py:298 the limit of --allow-root... -> notes.md
- Follow-up: note: .sdlc/runtime/tasks/1306-one-landing-path/1306-solo-L3.md the... -> notes.md
