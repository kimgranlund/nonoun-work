---
id: T-1158
issue: 358
title: "sdlc: bench-summary.sh survives a step dir with no runs.jsonl"
type: bug             # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1158-t1158
worktree: ../nonoun-work.worktrees/T-1158-t1158
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`bench-summary.sh` counts a step directory with no `runs.jsonl` as zero builder attempts instead of failing with an arithmetic syntax error.

## Context
- From the T-1154 solo: `plugins/sdlc/scripts/bench-summary.sh:22` runs `jq -s ... "$s/runs.jsonl" 2>/dev/null || echo 0`. With the file missing, `jq` prints `0` and exits 2, so `|| echo 0` adds a second `0` and `$((attempts + 0\n0))` is a syntax error (exit 1).
- A step dir without `runs.jsonl` happens when a step was planned but never run.
- outcome metric: `bench-summary.sh` exit code on a results dir with one step dir lacking `runs.jsonl`, before: 1.

## Acceptance criteria
- A new case in `plugins/sdlc/scripts/codex-selftest.py` (or `run-selftest.sh`) builds a results dir with a step dir that has no `runs.jsonl`; it fails on the base script and passes after the fix, with that step counted and 0 attempts.
- Existing bench counts are unchanged (the T-1154 exact-pass test still passes).
- `shellcheck --severity=warning plugins/sdlc/scripts/*.sh` passes, and `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` passes; `git diff --check` passes.

## Outcome

2026-12-19 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 487d02a4ffca
- Changed: see commits
- Commits: 36ba310 T-1158: bench-summary survives a step dir with no runs.jsonl; 67412ac T-1158: record lane T-1158-t1158
- Check: 1 New selftest case for a step dir with no runs.jsonl fails on base, passes after fix: pass
- Check: 2 Existing bench counts unchanged (T-1154 exact-pass test passes): pass
- Check: 3 shellcheck, check.sh --changed, git diff --check pass: pass
