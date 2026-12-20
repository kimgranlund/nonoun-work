---
id: T-1177
issue: 377
title: "sdlc: roles prefer local, granular checks over CI for verification"
type: feature        # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1177-t1177
worktree: ../nonoun-work.worktrees/T-1177-t1177
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
SDLC roles prefer local, granular checks over CI for review and verification: they run the narrowest local command that proves a criterion, and never trigger, rerun or wait on paid CI to verify a step or ticket.

## Context
Maintainer direction (2026-12-20): "SDLC agents in general should have a posture to want to avoid heavy use of CI for review / verification and instead prefer to run such things locally and focus on more granular and performant work." It follows T-1175, which moved this repo's design browser suite out of release CI (1.0.66 release CI used 1,593 job-seconds; 1.0.67 used 483, `gh run view`).

The posture is a consumer-facing default of the sdlc plugin, not only this repo's runbook. It covers:
- Builders, solos and verifiers run the checks a criterion names locally, scoped to the change (`check.sh --changed`, one selftest, one test file) before any wider tier. They never push to trigger CI, dispatch a workflow, retag, or rerun a CI job to verify.
- Planners write acceptance criteria as local commands. A ticket about CI itself is checked by reading the workflow and with local workflow checks, not by running it.
- The factory and hybrid sessions treat CI as a release backstop, one run per release, and ask before any extra CI run.

Write the posture once, in the sdlc guidance a role already reads (the shared rules the roles preload, or the role files), and point the others at it; keep one home per fact. Agent files with level variants (`planner-L1.md` and so on) and Codex role definitions are generated: change the source and regenerate.

Add one mechanical check, because the defect (CI cost) happened: `steps.py lint` warns on an acceptance criterion that needs a CI run (`gh workflow run`, `gh run rerun`, `gh run watch`, a tag push), with a selftest and a control.

Verifier: run the lint selftest and its control locally; no CI run is needed or allowed.

## Acceptance criteria
- [ ] One home states the local-first posture; the solo, builder, verifier, planner, factory and hybrid guidance each points to it or carries it (grep shows each), and generated variants match their sources (`codex_roles.py generate --check` and the repo's agent sync check pass).
- [ ] `steps.py lint` warns on a criterion that requires a CI run; its selftest has a case that warns and a control criterion (a local `check.sh --changed`) that does not.
- [ ] `check.sh --changed`, `check.py`, `docs_check.py` and `check-packaging.py` pass; CHANGELOG Unreleased names the change.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 204dff20d793
- Changed: see commits
- Commits: c2eecf6 T-1177: sdlc roles prefer local, granular checks over CI for verification; b289c31 T-1177: record lane T-1177-t1177
- Check: 1 One home states the local-first posture; solo, builder, verifier, planner, factory and hybrid poi...: pass
- Check: 2 `steps.py lint` warns on a CI-run criterion; selftest has a warning case and a local control: pass
- Check: 3 `check.sh --changed`, `check.py`, `docs_check.py`, `check-packaging.py` pass; CHANGELOG Unrelease...: pass
- Follow-up: note: redck.py deviations printed no process deviation lines, and the... -> notes.md
- Follow-up: note: the lint regex \sv\d in plugins/sdlc/scripts/steps.py treats any... -> notes.md
