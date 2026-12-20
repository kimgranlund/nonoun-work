---
id: T-1175
issue: 375
title: "repo: release CI drops the design browser job; it runs locally before each tag"
type: chore           # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1175-t1175
worktree: ../nonoun-work.worktrees/T-1175-t1175
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Release CI stops running the design browser suite; the factory runs it locally before each tag and records the result in the release report.

## Context
Maintainer decision (2026-12-19): paid CI is expensive, and the `design-browser` job is about 80% of each release run (1,288 of 1,593 job-seconds on 1.0.66, run 50586909459). Choice: run it locally only. The suite is `scripts/check-design-browser.sh <playwright project>` (bounded calls with `--results`, `--only pending`, `--window`, `--summary`, about 18 minutes); today it runs locally only when browser scripts change. The `check` job (sdlc fast tier plus the Node design gate, about 5 minutes) stays in CI. Also fix the stale "25 node checks" comment in `.github/workflows/release-check.yml` (28 now).

Files: `.github/workflows/release-check.yml`, `docs/references/release.md` (the release runbook), `plugins/design/AGENTS.md` where it says the browser half runs in CI, and any check that asserts the workflow's jobs.

Verifier: no CI run is needed or allowed; check the workflow by reading it and with any local workflow check the repo has.

## Acceptance criteria
- [ ] `.github/workflows/release-check.yml` has no design-browser job; the `check` job is unchanged apart from the stale comment.
- [ ] The release runbook makes the local browser suite a step before tagging and adds a Verification row for it in the release report template; `plugins/design/AGENTS.md` and any doc that says CI runs the browser suite say it runs locally.
- [ ] Every repo check that reads the workflow (check.py, check-packaging.py, docs_check.py, check.sh --changed) passes.

## Outcome

2026-12-19 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: bfcda5cf43bd
- Changed: see commits
- Commits: 9686a2d T-1175: release CI drops the design browser job; it runs locally before each tag; 8ca5863 T-1175: record lane T-1175-t1175
- Check: 1 `.github/workflows/release-check.yml` has no design-browser job; the `check` job is unchanged apa...: pass
- Check: 2 Runbook makes the local browser suite a pre-tag step with a Verification row; design AGENTS.md sa...: pass
- Check: 3 Every repo check that reads the workflow passes: pass
- Follow-up: note: plugins/design/AGENTS.md:78 ends "the release runbook keeps the... -> notes.md
