---
id: T-1108
issue: 299
title: "brand-methodology-rules: specialist drawing, territories and rollout"
type: feature        # feature | bug | chore | spike | idea
status: claimed       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1108-t1108
worktree: ../nonoun-work.worktrees/T-1108-t1108
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`brand-methodology-rules` covers three expression and stewardship practices: an on-demand iconographer and typographer role, visual territories with construction rules and failure cases, and a rollout check of approved identity changes (#282, #284, #287).

## Context
- Sources: issues #282 (P1), #284 (P1) and #287 (P2).
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view <n>`. Its acceptance checks state the intent; the criteria below are what this ticket must show.
- Read `plugins/brand-design/AGENTS.md` before editing. A local change from the source is recorded there as earlier tickets did. A skill in another plugin is named, never linked. Never open a `.name-map*` file.
- Examples and fixtures are synthetic. Name no real brand, client or person.
- Targets: `skills/brand-methodology-rules/references/creative-collaboration.md` and `team-operations-by-phase.md`, linked to the generative and editorial restraint tests in `skills/brand-rubrics/references/rubric-visual-identity.md` for #284.

## Do
- #282: when the Design Director delegates drawing, the brief that fixes the concept and placements, the inspection points (tangents, joins, stroke, counters, margins, overshoot, baseline) with one intentional optical correction, direct scaling against a tuned small drawing with one recorded defect, and deliverables; review and approval stay with their owners.
- #284: per territory the concept, mechanism, invariant, variables, construction, application, failure case and reduction rule; two territories with a lead; one territory across square, poster and banner; a redundant-cue composition against its reduction; a second-maker handoff test.
- #287: a rollout table (surface, source master, treatment, verification, owner, result) with a compact header, favicon, distributed asset, docs example and archive; a stale active asset and a duplicated mark flagged while a documented historical asset is kept; outstanding surfaces with a review date; a revised decision reopening its checks. Use the existing ledger for history.

## Acceptance criteria
- team-operations-by-phase.md (and creative-collaboration.md for #282) hold all three, and #284 links the rubric's restraint tests.
- The rollout example names its two flagged cases and its kept historical exception.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.
