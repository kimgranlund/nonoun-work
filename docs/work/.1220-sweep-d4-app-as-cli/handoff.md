---
id: T-1220
issue: 555
title: "dev-tools: D4 Reject stale writes and protect short values in app-as-cli proofs"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1220-t1220
worktree: ../nonoun-work.worktrees/T-1220-t1220
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Keep the two runnable app-as-cli examples faithful to their completion and recording contracts.

## Context
Sources: #482, #483

Both existing proofs in `plugins/dev-tools/skills/app-as-cli/scripts` pass while missing failures at completion. A sibling write updates the handle used for comparison, and text scrubbing skips strings shorter than three characters.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #482 From `plugins/dev-tools/skills/app-as-cli` run #482 Steps to reproduce. Compare `h.snapshot()` immediately before and after `a.release()`, then dispatch a fresh write.
- #483 Run #483 Steps to reproduce in the same skill with `Q`, `QA` and `QAB` as both the path and preview URL.

## Expected
- #482 The older release returns `('stale_target', 'revision')` with no change to document, mirror, undo or handle. A new dispatch can use the updated handle.
- #483 Retain safe field names and error categories in saved failures and crashes for any input length.

## Actual
- #482 Both releases returned `ok`. The older result replaced `newer`, undo grew to two entries and all four snapshot fields changed. A fresh write succeeded.
- #483 Both `Q` and `QA` survived in script, diagnostics and crash. `QAB` was absent from every file. The existing proof still passed all 37 checks.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #482 Run `python3 -B plugins/dev-tools/skills/app-as-cli/scripts/stale_target_proof.py`. The new reverse completion case must keep `newer` and one undo entry, reject the stale reply and accept a fresh write. Require exit 0 with both existing faulty hosts still detected.
- [ ] #483 Run `python3 -B plugins/dev-tools/skills/app-as-cli/scripts/recording_proof.py`. Require exit 0 with no markers in any of seven saved outputs and intact field-specific messages. `python3 -B plugins/dev-tools/skills/app-as-cli/scripts/recording_proof.py --leak-only` must exit 1 identifying only the deliberate diagnostics leak.

## Implementation plan

### Step 1: Compare each write with its dispatch revision
level: L1

#### Do
In `stale_target_proof.py` re-resolve identity at completion, then compare the live revision with captured `expected` before mutating or publishing. Add #482 to `CASES` using `unchanged` around the rejected release, then dispatch and release a fresh write on that handle.

#### Verification
Run `python3 -B plugins/dev-tools/skills/app-as-cli/scripts/stale_target_proof.py`. Require zero correct-host failures and unchanged expected failure sets for `rebind` and `accept_stale`.

### Step 2: Build durable errors from safe fields
level: L2

#### Do
In `recording_proof.py` replace raw exception interpolation and length-based scrubbing with fixed safe messages keyed by operation and error category, using `{path}` and `{url}` and a safe fallback. Exercise #483 in `main` with separate temporary recordings. Compare all seven saved files for `Q`, `QA`, `QAB` and `a` against the same safe output, asserting intact words even for a common letter.

#### Verification
Run `python3 -B plugins/dev-tools/skills/app-as-cli/scripts/recording_proof.py` and `python3 -B plugins/dev-tools/skills/app-as-cli/scripts/recording_proof.py --leak-only`. Expect exits 0 and 1 respectively. Preserve replay and scanner controls.

## Constraints
Limit edits to these two synthetic Python proofs. Keep the deliberate faults, exact failure checks and zero live input reads. Do not record raw exception text or replace individual letters throughout messages.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 7f6dd2bd1247
- Changed: see commits
- Commits: d9e8896 T-1220: app-as-cli rejects stale writes and protects short values in its proofs; 2f08609 T-1220: record lane T-1220-t1220
- Check: 1 #482 stale_target_proof.py: pass
- Check: 2 #483 recording_proof.py: pass
- Follow-up: note: references/ and plugins/dev-tools/AGENTS.md edits exceed the ticket... -> notes.md
