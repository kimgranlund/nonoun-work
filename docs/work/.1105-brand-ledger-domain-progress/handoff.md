---
id: T-1105
issue: 288
title: "brand-guidelines: domain progress beyond a chosen direction"
type: feature        # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1105-t1105
worktree: ../nonoun-work.worktrees/T-1105-t1105
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`guidelines_ledger.py` tracks each guidelines domain through absent, direction chosen, in development, specified and verified, so one live choice no longer marks a domain resolved (#280).

## Context
- Source: issue #280 (P0). Today `coverage()` in `plugins/brand-design/scripts/guidelines_ledger.py` reports a domain resolved after one choice, against the drill-down rule in `skills/brand-guidelines/references/the-loop.md`.
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view <n>`. Its acceptance checks state the intent; the criteria below are what this ticket must show.
- Read `plugins/brand-design/AGENTS.md` before editing. A local change from the source is recorded there as earlier tickets did. A skill in another plugin is named, never linked. Never open a `.name-map*` file.
- Examples and fixtures are synthetic. Name no real brand, client or person.

## Do
- Add the progress states with explicit deferrals and reasons; verified needs linked evidence of an application, and superseding a decision marks affected verification stale. Keep the append-only history and map older ledgers to the new report.
- Update the-loop.md (and any skill text that reads coverage) so validation, coverage, assembly and the written procedure agree.

## Acceptance criteria
- The selftest's one-choice fixture reports color as direction chosen with its open decisions, not resolved; a negative control restoring the old rule fails.
- The selftest covers an older ledger, an empty domain, partial decisions, a deferral listed apart, a verified domain with evidence, and a stale verification after a supersede.
- `(cd plugins/brand-design && python3 -I scripts/guidelines_ledger.py selftest)` passes.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.

## Outcome

2026-12-18 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: ef5b17dcd770
- Changed: see commits
- Commits: 7e717c4 T-1105: brand guidelines ledger tracks domain progress by state; 62fb453 T-1105: record lane T-1105-t1105
- Check: 1 One-choice fixture reports color as direction chosen with open decisions; negative control restor...: pass
- Check: 2 Selftest covers older ledger, empty domain, partial decisions, deferral listed apart, verified do...: pass
- Check: 3 `(cd plugins/brand-design && python3 -I scripts/guidelines_ledger.py selftest)` passes: pass
- Check: 4 `python3 scripts/check-packaging.py` and `git diff --check` pass: pass
- Follow-up: decide: plugins/brand-design/scripts/guidelines_ledger.py coverage, current... -> notes.md
- Follow-up: decide: plugins/brand-design/skills/make-brand-guidelines/assets/calibratio... -> notes.md
