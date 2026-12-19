---
id: T-1125
issue: 324
title: "make-brand-guidelines: calibration replay runs from the plugin tree"
type: bug             # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1125-t1125
worktree: ../nonoun-work.worktrees/T-1125-t1125
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`make-brand-guidelines`' calibration `replay.py` runs from the plugin tree instead of failing on a missing `bin/` path (found by the T-1105 and T-1106 solos).

## Context
- Source: T-1105 and T-1106 solo reports. `plugins/brand-design/skills/make-brand-guidelines/assets/calibration/replay.py` calls a `bin/` path (`bin/guidelines-ledger`, `bin/corpus-provenance`) that exists only in a stamped corpus, so running it directly fails, at base as well. `scripts/calibration_replay.py selftest` passes.
- Read `plugins/brand-design/AGENTS.md`.

## Do
- Make the asset resolve the plugin script when no stamped `bin/` exists (or document and test that it only runs in a stamp, with a clear message), whichever the stamping contract intends.

## Acceptance criteria
- Running the asset's replay from the plugin tree either passes or exits with a one-line message naming the stamp it needs; a test covers the chosen behaviour.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.

## Outcome

2026-12-18 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: e034c86e492a
- Changed: see commits
- Commits: 24d403b T-1125: brand calibration replay asset runs from the plugin tree; 091b5b2 T-1125: record lane T-1125-t1125
- Check: 1 Running the asset's replay from the plugin tree either passes or exits with a one-line message na...: pass
- Check: 2 `python3 scripts/check-packaging.py` and `git diff --check` pass: pass
- Follow-up: note: issue #324 plan Build 1 resolve one pair relative to the file, bin/... -> notes.md
- Follow-up: note: plan Build 2 incomplete or missing layout exits nonzero with one... -> notes.md
- Follow-up: note: plan Build 3 README describes both layouts and the command... -> notes.md
- Follow-up: note: plan Verify subprocess from unrelated cwd, bin/ precedence, removed... -> notes.md
- Follow-up: note: plan gate commands replay.py and selftest from... -> notes.md
