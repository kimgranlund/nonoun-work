---
id: T-1174
issue: 374
title: "repo: context_review selftest fails and no gate runs it"
type: bug             # feature | bug | chore | spike | idea
status: claimed       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1174-t1174
worktree: ../nonoun-work.worktrees/T-1174-t1174
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`python3 scripts/context_review.py selftest` passes on main, and a gate runs it so a new model-invocable skill without probes fails before release.

## Context
Found 2026-12-19 while building T-1172: on main the selftest fails one check, "each model-invocable skill has 2 positive and 1 near-miss probe (wrong: ['code-projects:transfer', 'sdlc:anchors'])". `sdlc:anchors` came in T-1166 (release 1.0.65) and `code-projects:transfer` earlier; neither added probes to `scripts/context_review_probes.json`. Release CI and the full `check.sh` stayed green because no job runs this selftest.

Files: `scripts/context_review_probes.json`, and the check that should run the selftest (`plugins/sdlc/scripts/check.sh` or `scripts/check-design.sh`, whichever owns repo-level selftests).

Verifier: before writing a verdict, run the selftest yourself and your own negative control (remove one skill's probes in a scratch copy and run the gate). The gate belongs in a local check that the release CI fast job already runs; it must not add a new CI job.

## Acceptance criteria
- [ ] `python3 scripts/context_review.py selftest` exits 0 on the lane.
- [ ] A gate in the release checks runs it; a copy with one skill's probes removed fails that gate, shown as a negative control.
