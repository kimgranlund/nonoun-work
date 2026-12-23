---
id: T-1295
issue: 668
title: "sdlc: a passing gate is not refused because its log quotes 'no tests ran'"
type: bug             # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-22
claimed_by: nonoun-author 2026-12-22
branch: lane/T-1295-t1295
worktree: ../nonoun-work.wt/T-1295-t1295
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A land gate counts as empty only when a test runner itself says it ran no tests.

## Context
The first live run with `write_areas: on` had a gate of 10 passing jobs refused after 32 minutes: `gate vacuous: ... ran no tests`. `VACUOUS_GATE` in `plugins/sdlc/scripts/gate_receipt.py` searches the whole log for `Ran 0 tests`, `no tests ran` or `collected 0 items`, and the `gate_receipt` selftest prints `red without the rule (a run of no tests): "... no tests ran ..."`. `fanout.py` uses the same pattern (`gate_vacuous`), so every landing whose gate runs that selftest is refused, `check.sh --fast` included.

## Acceptance criteria
- [ ] 1. A log line that only quotes one of the phrases, as the `gate_receipt` selftest prints it, does not make a gate empty, in `gate_receipt.py` and in `fanout.py`.
- [ ] 2. The runners' own lines still do: `Ran 0 tests in 0.000s`, `=== no tests ran in 0.01s ===`, `no tests ran in 0.01s` (pytest -q) and `collected 0 items`, also with the `[tag] ` that `fanout.py` puts before each log line, with leading spaces, with colour codes, and with a carriage return at the end.
- [ ] 3. The output of `python3 plugins/sdlc/scripts/gate_receipt.py selftest` itself is judged as a gate that ran tests; a case or a check shows it.
- [ ] 4. `gate_receipt.py selftest` passes, and each new case fails without the change. The cases of `fanout.py` that use the rule pass (`fanout.py selftest`, the shard with case 19).

## Constraints
- Touch only the files below, plus one changelog fragment.
- No GitHub writes, no CI, no paid calls, no installs.
- Files: `plugins/sdlc/scripts/gate_receipt.py`, `plugins/sdlc/scripts/fanout.py`
- Shared: `changelog.d/**`, `plugins/design/changelog.d/**`
