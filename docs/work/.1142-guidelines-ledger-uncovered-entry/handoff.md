---
id: T-1142
issue: 342
title: "brand-design: a new uncovered live entry drops a verified domain"
type: bug             # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A brand-guidelines verification stops counting as `current` once a new live entry it does not cover is added, as `the-loop.md` states.

## Context
- From the T-1105 verifier (`docs/work/NOTES.md`, follow-up on `plugins/brand-design/scripts/guidelines_ledger.py`).
- `guidelines_ledger.py` coverage computes `current = [v ... all(c in live_ids ...)]`: a verification stays current while every entry it covers is still live, so adding a new uncovered live entry without superseding anything leaves the domain verified. `the-loop.md` says the domain drops back to specified "until a new verification covers the live entries".
- Factory default (the doc is the contract): make the code require that a current verification covers every live entry of its domain. If that breaks a documented flow elsewhere, stop and report it instead of rewording the doc.
- brand-design and rsi never reference each other. Fixtures are synthetic; do not open any `.name-map*` file.
- outcome metric: the new selftest case, before: fails (domain stays verified).

## Acceptance criteria
- The ledger selftest (or test file) gains a case: verify a domain, add a new live entry that supersedes nothing, and the domain reads specified, not verified; it fails on the base code and passes after.
- Existing ledger tests and the calibration replay (`assets/calibration/replay.py`, per T-1125) pass.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.

## Outcome

2026-12-19 · lane: full L2 · verdict: closed by reason (already fixed: T-1106 (8e9ae70f5) added _covers_every_live as coverage()'s covers_rule (guidelines_ledger.py:252-278) with a selftest case and old-rule negative control; selftest OK on main) · verifier: none · base: 7f23dc382732
- Changed: see commits
- Commits: 067c4ed T-1142: record lane T-1142-t1142
