---
id: T-1312
issue: 685
title: "sdlc: a gate that builds is not skipped when a later gate still has to run"
type: bug             # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1303]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-24
claimed_by: nonoun-author 2026-12-24
branch: lane/T-1312-t1312
worktree: ../nonoun-work.wt/T-1312-t1312
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A later gate never tests build output that is missing or old because the gate that makes it was skipped.

## Context
`gate_receipt.reuse` skips a gate that a green receipt covers. A gate whose command installs packages is skipped only when every later gate is covered too. A build gate has no such rule: its output is often ignored by git, so it is not part of the tree the receipt names, and the later gate runs without it (read from the code, T-1269).

## Acceptance criteria
- [ ] 1. `reuse` skips a gate only when every later gate is covered too, whatever its command is. The rule for install words is gone, since this one includes it.
- [ ] 2. A single gate, and a list whose gates are all covered, are skipped as before.
- [ ] 3. Selftest cases: a covered build gate before an uncovered one runs; both covered are skipped; a gate after the uncovered one does not matter. Each fails when its rule is removed.
- [ ] 4. `docs/references/sdlc-internals.md` and the help text of `fanout.py` say it, if they name the install rule today.

## Constraints
- Starts after release 1.0.88 (maintainer decision 2026-12-24).
- No GitHub writes, no CI, no paid calls, no installs.
- Files: `plugins/sdlc/scripts/gate_receipt.py`, `plugins/sdlc/scripts/fanout.py`
- Shared: `changelog.d/**`, `docs/references/sdlc-internals.md`
