---
id: T-0988
title: "steps.py amend and swap refuse an unrecorded retag base when no dispatch record exists"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0988-t0988
worktree: ../nonoun-work.worktrees/T-0988-t0988
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
steps.py amend and swap refuse an unrecorded retag base when no dispatch record exists.

## Intent
- Do:
  - First confirm on current main: `plugins/sdlc/scripts/steps.py` `red_green_at_base` (about line 4616) checks the base against `dispatched_bases` only when a builder or solo `*.dispatch.json` exists; with none (a `run.sh`-only flow), a `base:` line or `base-sha` file naming any older ancestor is still accepted.
  - Bind the base in that case to a record the builder cannot write, such as the base `run.sh` records for the attempt; with no such record either, refuse the retag and name what is missing.
  - Add a selftest case as its own case: no dispatch record, a forged `base:` line naming an older ancestor, and the retag is refused. It must fail on the current code.
- Non-goals: no change when a dispatch record exists (T-0973 covers it).
- Done when: the criteria pass.
- (gap: which record run.sh leaves that can bind the base; default: refuse when no recorded base exists)

## Context
- Left open by T-0973 (closed 2026-12-10). Its verifier noted: "plugins/sdlc/scripts/steps.py:4615 When no dispatch record exists (run.sh-only flow), a `base:` line or base-sha file is still trusted." Read T-0973's Outcome before changing the code it touched.
- Plugin rules and checks: `plugins/sdlc/AGENTS.md`.

## Acceptance criteria
- `python3 plugins/sdlc/scripts/steps.py selftest` exits 0 (the check.sh shard jobs count), and the new case fails with the fix reverted (show the red run).
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0; `git diff --check` is clean.

## Constraints
- The failing test lands with the fix. No em dashes. No changelog, no version bump.

## Replan (2026-12-10, maintainer choice after attempt 1)
Attempt 1 made amend and swap refuse whenever no dispatch record exists. That breaks the Codex backend, which runs roles through `run.sh` and writes only `base-sha`. Keep attempt 1's refusal and its tests, and add one accepted source:
- `run.sh` writes the base it resolved (`base` at `run.sh` about line 536 to 556) as `base_sha` in the `runs.jsonl` row it appends (about line 753), beside `attempt_id`.
- `dispatched_bases` in `steps.py` also accepts the `base_sha` of `builder` and `solo` rows in the records dir's `runs.jsonl`, so a `run.sh`-only flow retags when the base matches, and a forged `base:` line or `base-sha` that matches no recorded base is still refused.
- Add a selftest case: no dispatch record, a `runs.jsonl` builder row naming the honest base, and the retag is accepted; the forged-base case still refuses. Run the `run.sh` selftest or the check that covers its row shape.

## Outcome

2026-12-10 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 5ae1b8ef9b17
- Changed: see commits
- Commits: 8e76e01 T-0988: record lane T-0988-t0988
- Check: 1 `python3 plugins/sdlc/scripts/steps.py selftest` exits 0, and the new case fails with the fix rev...: pass
- Check: 2 `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0; `git diff --check` is clean: pass
