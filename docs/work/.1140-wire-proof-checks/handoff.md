---
id: T-1140
issue: 340
title: "gates: run the six unwired proof checks"
type: chore           # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1140-t1140
worktree: ../nonoun-work.worktrees/T-1140-t1140
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Six checks that no gate runs today run in the gate that owns their files, so a change that breaks one goes red before a release.

## Context
- Maintainer decision 2026-12-19: wire all six in one ticket.
- The six, each a runnable proof that exits non-zero on failure:
  - `plugins/sdlc/skills/checks-that-bite/scripts/rollback_proof.py` (T-1128)
  - `plugins/sdlc/skills/checks-that-bite/scripts/cache_probe.py` (T-1129; needs a browser, so it may skip cleanly when none is present)
  - `plugins/sdlc/skills/architect/references/resource_budget_example.py` (T-1133)
  - `plugins/dev-tools/skills/app-as-cli/scripts/recording_proof.py` (T-1126)
  - `plugins/dev-tools/skills/app-as-cli/scripts/stale_target_proof.py` (T-1127)
  - `scripts/test-design-browser.sh` (T-1136, T-1139; stubs only, about 70 s)
- Gates: `plugins/sdlc/scripts/check.sh` (its `job fast|full <name> <cmd>` list; `--changed` selects jobs by path), and `scripts/check-design.sh` for the design suite. The validation matrix in `docs/references/maintainer-guide.md` names which gate owns which paths. Pick the gate whose selection covers each file; if none covers dev-tools, add the two app-as-cli proofs as `check.sh` jobs selected by their paths.
- Read each proof's usage line first: some take a scratch dir or flags. A proof that needs a browser or network must not make the gate red on a machine without one: skip with a printed reason.
- outcome metric: count of the six that some gate runs, before: 0.

## Acceptance criteria
- Each of the six runs as a named job in a gate, and a change to that file selects the job under `--changed`.
- A negative control per new job: a scratch copy with the proof's key assertion broken makes the job fail (show one command and its output per job).
- `bash plugins/sdlc/scripts/check.sh --changed <base>` and `bash scripts/check-design.sh --changed <base>` pass on the built tree.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.

## Outcome

2026-12-19 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: be364984e57b
- Changed: see commits
- Commits: 865d4a1 T-1140: gates run the six proof checks; 8f2b931 T-1140: record lane T-1140-t1140
- Check: 1 Each of the six runs as a named job in a gate, and a change to that file selects the job under `-...: pass
- Check: 2 A negative control per new job: pass
- Check: 3 `check.sh --changed <base>` and `check-design.sh --changed <base>` pass on the built tree: pass
- Check: 4 `python3 scripts/check-packaging.py` and `git diff --check` pass: pass
- Follow-up: note: plugins/sdlc/skills/checks-that-bite/scripts/cache_probe.py: the... -> notes.md
- Follow-up: note: scripts/check-design.sh: --skills <dir> does not redirect the @repo... -> notes.md
- Follow-up: note: criterion 1 named job, selected by its file under --changed: met -> notes.md
- Follow-up: note: criterion 2 negative control per job: met -> notes.md
- Follow-up: note: criterion 3 both gates pass at base be364984e: met -> notes.md
- Follow-up: note: criterion 4 check-packaging and git diff --check: met -> notes.md
- Follow-up: note: no-browser behavior: met -> notes.md
- Follow-up: note: dev-tools absent consumer install: met -> notes.md
- Follow-up: note: check_select: selftest check_select selftest: PASS; select... -> notes.md
