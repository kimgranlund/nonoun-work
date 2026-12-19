---
id: T-1149
issue: 349
title: "chore: sdlc: document the cache probe interpreter fallback"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1149-t1149
worktree: ../nonoun-work.worktrees/T-1149-t1149
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
budget_usd: 5
---

## Goal
Explain when the cache probe runs Chromium, how to override the interpreter and what a successful skip means.

## Context
Follow-up to #340 and #328. The [release notes](https://github.com/kimgranlund/nonoun-work/blob/fde9f61d2/docs/reports/2026-12-19-release-1-0-59.md#L62) and the T-1140 entry in `docs/work/NOTES.md` imply that the environment variable is mandatory. [The gate](https://github.com/kimgranlund/nonoun-work/blob/fde9f61d2/plugins/sdlc/skills/checks-that-bite/scripts/cache_probe.py#L352-L365) defaults to the current interpreter.

On v1.0.59, Python Playwright 1.65.3 ran Chromium 159 with the variable unset. A clean Python without Playwright printed an explicit skip after its self-test. The tag's [CI job](https://github.com/kimgranlund/nonoun-work/actions/runs/50513937371/job/155864124040) also skipped browser execution.

## Acceptance criteria
- Document default and override behavior, prerequisites, the self-test and the explicit skip. Separate probe exit 3 from gate exit 0 on that skip.
- Correct the misleading T-1140 guidance and release summary with a dated clarification where appropriate. Preserve the historical CI result.
- Demonstrate unset, explicit working interpreter and missing-dependency cases. No change to runtime behavior or CI dependencies.

## Outcome

2026-12-19 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 05513dd71a58
- Changed: see commits
- Commits: 4bd8b33 T-1149: document the cache_probe interpreter default and override; 132e11a T-1149: record lane T-1149-t1149
- Check: 1 Document default and override behavior, prerequisites, the self-test and the explicit skip; separ...: pass
- Check: 2 Correct T-1140 guidance and release summary with dated clarification, preserve historical CI result: pass
- Check: 3 Demonstrate unset, explicit working interpreter and missing-dependency cases; no runtime or CI ch...: pass
- Check: 4 (issue #349 plan gate 1) First two cases print a Chromium version and control result; third print...: pass
- Check: 5 (issue #349 plan gate 2) Record commands, status, excerpts; review git grep for contradictions; c...: pass
- Follow-up: note: CHANGELOG.md still repeats the old T-1140 "only with... -> notes.md
- Follow-up: note: the #349 plan preamble asks to record the tested revision and... -> notes.md
