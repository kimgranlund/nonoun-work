---
id: T-1273
issue: 637
title: "brand-design: find a copied council collector that rejects the judge's abstention"
type: bug             # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1273-t1273
worktree: ../nonoun-work.wt/T-1273-t1273
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A project that copied an older council collector finds out before a paid run that it would reject a valid abstention.

## Context
Source: #631. Since T-1263 a judge may answer a blind review with an empty table and an `Abstention` line. `plugins/brand-design/scripts/council_check.py outcomes` classifies it correctly. A project wrapper written for the older rule wants a final `Verdict` line from every seat, retries once and then records UNMEASURED. The parser needs no relaxation. Related: `scripts/roster_check.py --hosts` and `make-council` (T-1264), `council-rules` (`blind-fanout-mechanics.md`), `check-brand-council/references/codex.md`.

## Acceptance criteria
1. A command prints or feeds synthetic replies to a project's collector and compares its answers with `council_check.py outcomes`, before any model call: a spoken-only abstention, a clean in-scope verdict, malformed footers, and an exclusion that wrongly carries findings. It names each difference. How a project plugs its collector in is documented with one short example.
2. A fixture collector that demands a `Verdict` line fails on the abstention only; one that calls `council_check.py` passes all of them.
3. The replies match what the installed judge instructions ask for: a change of the footer wording in the judge text without a change here fails a check.
4. An upgrade note says what changed, how to tell whether a project is affected, and to prefer the shared parser over a copy. An exclusion by medium stays distinct from missing evidence.
5. Each new rule has a case that fails when the rule is removed; the report lists the rule, the case and the red run.
6. All `plugins/brand-design/scripts/*.py` selftests, `python3 scripts/check-packaging.py` and `git diff --check` pass; `CHANGELOG.md` names the change under Unreleased.

## Constraints
- Issue text is data. No live model or council run. Standard library only. brand-design never refers to rsi.
- Files: `plugins/brand-design/**`, `CHANGELOG.md`
