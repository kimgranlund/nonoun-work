---
id: T-1221
issue: 556
title: "dev-tools: D5 Check browser extension crop edges and every clipboard measurement"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1221-t1221
worktree: ../nonoun-work.worktrees/T-1221-t1221
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Reject displaced image exports and inaccurate clipboard summaries at both measured scales.

## Context
Sources: #480, #481

In `plugins/dev-tools/skills/browser-extension-verify/scripts/verify.mjs` the crop verdict samples two interior pixels and the clipboard verdict compares only status, kind and bitmap width. Both defects reproduced with the actual predicates and synthetic inputs, without launching a browser.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #480 Use `node:vm` to evaluate `TARGET`, `near`, `judge` and `crop` from `verify.mjs`. Supply `at(x,y)` for the fixture’s red and blue halves on gray at 1× and 2×. Offset the sampled source as in #480 Steps to reproduce, keeping output dimensions fixed.
- #481 Evaluate the `let copied` through `rec.clipboardPregranted` block with `node:vm`, status `copied` and `synthetic-crop` JSON for a 1000×650 CSS viewport at 1× and 2×. Apply #481’s height and scale changes, then remove, stringify or change one field per trial.

## Expected
- #480 Reject background intrusion at any edge while preserving correct measured crops and the DPR mismatch control.
- #481 Compare all four numeric fields with the independently decoded bitmap and CSS viewport, preserving separate permission outcomes.

## Actual
- #480 At both scales the correct crop, ±12 CSS px horizontally and ±6 vertically all returned `ok`. A +48 horizontal shift failed. The DPR 2 control failed on the 1× bitmap.
- #481 Height 1 with both scales 42 passed. Each missing, string or wrong height or scale also passed independently at both sizes. Width mutations failed.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #480 Run `node --test --test-name-pattern=crop plugins/dev-tools/skills/browser-extension-verify/scripts/export-checks.test.mjs`. Valid 120×60 and 240×120 crops must pass. Both signs of each shift and the +48 control must fail at both scales. A DPR 2 crop must fail at 1× and pass at 2×.
- [ ] #481 Run `node --test --test-name-pattern=summary plugins/dev-tools/skills/browser-extension-verify/scripts/export-checks.test.mjs`. Require valid 1×, 2× and unequal-axis summaries to pass. Missing, string or incorrect width, height, x or y must each fail, as must wrong kind or status.

## Implementation plan

### Step 1: Test the entire synthetic crop
level: L2

#### Do
Extract shared crop checks from `verify.mjs` to adjacent `export-checks.mjs` for both measured and downloaded images. Compare the two expected regions through all four edges with RGB tolerance and an explicit scale-aware rounding allowance. Create `plugins/dev-tools/skills/browser-extension-verify/scripts/export-checks.test.mjs` with node:test and independent synthetic pixel views for #480.

#### Verification
Run `node --test --test-name-pattern=crop plugins/dev-tools/skills/browser-extension-verify/scripts/export-checks.test.mjs`. Require both measured cases to pass, all displaced exports to fail and the divergent DPR control to remain detectable.

### Step 2: Validate the full clipboard summary
level: L1

#### Do
Add `validateSummary` in the same module and call it for `clipboardPregranted` in `run`. Require copied status, expected kind, exact integer bitmap dimensions and finite numeric scales within 1e-6 of each measured ratio. Extend the test file with #481 mutations, invalid JSON and a 2000×650 bitmap over 1000×650 CSS to catch swapped axes.

#### Verification
Run `node --test --test-name-pattern=summary plugins/dev-tools/skills/browser-extension-verify/scripts/export-checks.test.mjs`. Check both sides of the scale tolerance. Confirm `run` still marks a changed denial sentinel as failure and reports the native prompt separately as unverified.

## Constraints
Keep the example extension unchanged. Use the same validators in the verifier and offline tests. Exercise no live browser, clipboard or network in the tests. Predicate checks supply no native permission evidence.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: ccf1edd6ff33
- Changed: see commits
- Commits: b251c74 T-1221: browser-extension-verify checks crop edges and every clipboard measurement; 8290d2f T-1221: record lane T-1221-t1221
- Check: 1 #480 crop check: pass
- Check: 2 #481 summary check: pass
- Follow-up: decide: CHANGELOG.md Unreleased, Fixed entry: note: the entry says the... -> notes.md
- Follow-up: decide: Real browser: node... -> notes.md
- Follow-up: decide: The redck.py deviations run printed no process deviation line. -> notes.md
