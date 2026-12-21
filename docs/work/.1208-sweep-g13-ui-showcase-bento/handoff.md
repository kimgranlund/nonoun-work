---
id: T-1208
issue: 543
title: "design: G13 Check bento specimen content, scaling and face movement across modes"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1208-t1208
worktree: ../nonoun-work.worktrees/T-1208-t1208
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Make the final browser check reject missing examples, scaled controls and moving faces with diagnostics naming the affected specimen.

## Context
Sources: #408, #409, #417

The checker samples one scale component before switching modes, leaves standalone faces out of its rectangle inventory and trusts an explicit placeholder to identify unfinished slots. All three affect the verdict of `uiBentoCheck` in `plugins/design/skills/ui-showcase-bento/`.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #408 Use #408 Steps to reproduce and its one-button spec. Compare both vertical syntaxes with horizontal scaling and a dark-only transform on a non-invariant axis.
- #409 Use #409 Steps to reproduce. Move the dark button 8px right. Compare standalone `data-face="front"` and `data-part="front"`.
- #417 Follow #417 Steps to reproduce on the clean fixture in `scripts/check-fixtures.mjs`. Remove, duplicate or empty slot a. Also scaffold with `a.html` containing only `<!-- absent -->`.

## Expected
- #408 Check both scale components on the initial page and every visited combination, independent of invariance.
- #409 Include standalone faces exactly once in rectangle comparisons.
- #417 Require one owned slot with a real example or explained empty state, using placeholder severity for unfinished slots.

## Actual
- #408 Chromium passed both 120 × 16 vertical cases and the 60 × 16 dark-only case. Both horizontal syntaxes failed as expected.
- #409 The face moved from x=8 to x=16 and passed. Only group and specimen keys appeared. The part control failed invariance for `part:a/front`.
- #417 All four variants passed final checks with only grid warnings. The scaffold reported three filled. An explicit placeholder warned in draft and failed final.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #408 Run `node plugins/design/skills/ui-showcase-bento/scripts/check-fixtures.mjs`. Expect `scaled` for specimen a with `scaleY(.5)`, `scaleX(.5)`, `scale:1 .5` and `scale:.5 1`. Dark-only scaling must name a and `mode=dark` with invariance disabled. Restore light and pass the untouched 120 × 32 button.
- [ ] #409 Run `node plugins/design/skills/ui-showcase-bento/scripts/check-fixtures.mjs`. Require one `part:a/front` in `uiBentoRects()` and an invariance error naming it for either marker. Both attributes on one element still yield one key. A color-only change passes.
- [ ] #417 Run `node plugins/design/skills/ui-showcase-bento/scripts/check-fixtures.mjs`. Missing, duplicate, whitespace and comment-only slots must name a in draft warnings and final errors, including through the scaffold. Captions and adjacent or nested specimens cannot supply content. Text, SVG, runtime-mounted examples and explained `data-empty` pass. Unexplained empty states still fail.

## Implementation plan

### Step 1: Measure scales and named faces in each render
level: L2

#### Do
In `scripts/check.js`, inspect both independent scale values and both transform basis lengths without masking transforms when scale is set. Run this inside `layoutChecks` with the existing combination tag and retain zoom detection (#408). Add `[data-face]` to the shared selector so `rects` uses existing key precedence (#409). Extend `scripts/check-fixtures.mjs` with the two single-tile specs, recording keys and restored mode after fonts load. Update the six-case assertion in `scripts/bento.test.mjs` to require the expanded named cases.

#### Verification
Run `node plugins/design/skills/ui-showcase-bento/scripts/check-fixtures.mjs`. Require a real Chromium run. Each broken variant must trigger its own diagnostic. Pure rotation, unscaled controls and static faces must escape scale and movement errors.

### Step 2: Check the rendered slot owned by each specimen
level: L2

#### Do
For #417 use nearest-specimen ownership in `scripts/check.js` for completeness and edge checks. Remove the whole-specimen fallback. Ignore comments, whitespace, captions and nested specimens while accepting graphic and mounted content. In `scripts/scaffold.mjs` share blank-fragment handling between slot rendering and the filled count. Document it in `references/contract.md`. Add DOM mutations and file fragments to `scripts/check-fixtures.mjs` and collect draft and final results. In `scripts/bento.test.mjs` add a control that disables only the new slot check in a disposable rendered page.

#### Verification
Run `node --test --test-name-pattern="checker fixtures|render: every group" plugins/design/skills/ui-showcase-bento/scripts/bento.test.mjs`. Require no skips, two filled of three for the blank-file fixture, and #417 verdicts. The disabled check must let a missing slot through and turn its fixture result into a failure.

## Constraints
Use local Chromium with `BENTO_CHROME` if needed. Preserve combination limits, restoration, error deduplication, existing placeholder severity and packing. Keep the browser authoritative for hand-built pages and runtime content.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 3e017e2a095c
- Changed: see commits
- Commits: 43bfda7 T-1208: bento specimens are checked and fit; c8a8bb4 T-1208: record lane T-1208-t1208
- Check: 1 (#408) `node plugins/design/skills/ui-showcase-bento/scripts/check-fixtures.mjs` expects `scaled`...: pass
- Check: 2 (#409) one `part:a/front` in `uiBentoRects()`, invariance error naming it for either marker, both...: pass
- Check: 3 (#417) missing, duplicate, whitespace and comment-only slots name a in draft warnings and final e...: pass
- Check: 4 Step 2 verification: `node --test --test-name-pattern="checker fixtures|render: every group" plug...: pass
- Follow-up: note: scripts/check-fixtures.mjs, tile and slot batch output: several... -> notes.md
- Follow-up: note: Firefox and WebKit were not run, as the solo report states; the... -> notes.md
