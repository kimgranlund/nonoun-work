---
id: T-1200
issue: 535
title: "design: G5 Fit rendered controls from their measured edges, slots and corners"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1200-t1200
worktree: ../nonoun-work.worktrees/T-1200-t1200
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Make the geometry audit agree with rendered controls, including compact layouts, mixed borders, icons and proportional or continuous corners.

## Context
Sources: #383, #389, #390, #391, #392

The collector loses units and edge semantics. The fitter reuses a grid estimate for physical geometry. Verify the measurements in Chromium and test the resulting identities separately. Paths below are relative to `plugins/design/skills/ui-geometry` unless given from the repository root.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #383 Compare #383 NOISE example with `references/fit.md` and run `rg -n 'caretInset|--probe|13px|NOISE' plugins/design/skills/ui-geometry/{references/fit.md,scripts/icons.test.mjs,scripts/check-emit-browser.mjs}`.
- #389 Run #389 Steps to reproduce with `scripts/collect.js` and `fit()` in `scripts/fit.mjs`. Change only the child height to 22px for a third run.
- #390 Run both input orders from #390 Steps to reproduce in Chromium 161, then pass each collection to `fit()`.
- #391 Repeat #391 Steps to reproduce on isolated 32px and 48px square buttons. Also evaluate `uiGeometryObserve().detail.radii` after loading `scripts/observe.js`.
- #392 Use #392 What are you trying to do? in Chromium 161. Repeat with a visible 1px border, 2px padding and 11.85px child, then with round 8/5 and no border.

## Expected
- #383 Document one local fit and prove content alignment, slot clearance, first paint and native input while the grid stays fixed.
- #389 Use measured outer depth for physical identities while retaining the nominal padding estimate for grid fitting.
- #390 Infer I from a known text or icon edge including its border once, independent of writing direction and order.
- #391 Resolve both radius axes against each element’s own border box. Describe where a single scalar loses information.
- #392 Audit opt-in corners against their documented diagonal clearance and explain when a rendered check is needed.

## Actual
- #383 The guide distinguishes control text size from root size. The caret test uses standard 32px arithmetic and the browser checks emitted lengths. Neither measures compact controls on a fixed rack.
- #389 Both hosts measured 3px at q = 4. Only the bordered host fit used 2px, expecting height 28 and radius 6. The borderless 26/5 passed.
- #390 Physical left padding produced label insets 6 and 12. The first specimen set S to 26 or 20 and both shared-slot checks failed.
- #391 Chromium returned `25%`. The collector parsed 25 then capped it at 16 and 24 respectively. The observer omitted both as fully round. Fixed 8px produced 8 and `[8]`.
- #392 Computed shape was `superellipse(1.75)` but fit compared 11.28 to 13 and 11.85 to 14. The round 8/5 control passed.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #383 Run `node plugins/design/skills/ui-geometry/scripts/check-fit-browser.mjs compact`. Require a fixed 13px grid and ≤0.5 CSS px error before and after font and value changes with 0/1px borders. RTL inset 9 with border 1 gives 19px from left and 32px end padding. Verify narrow long text clears the slot, one late-mounted indicator before first paint and ArrowDown changes the native selection. A 2px caret-only shift must report control, direction and deviation.
- [ ] #389 Run `node --test plugins/design/skills/ui-geometry/scripts/fit.test.mjs`. Both 32px hosts pass 26/5 at depth 3, a 22px segment fails fill, missing border stays unknown and the existing card with a recorded extra border still fits 20px.
- [ ] #390 Run `node plugins/design/skills/ui-geometry/scripts/check-fit-browser.mjs edges`. LTR and RTL plain, leading and trailing buttons in both orders yield I = 6 and S = 20. Icon-only controls provide no spurious label inset. Increasing just one height from 32 to 36 must fail shared-slot consistency.
- [ ] #391 Run `node plugins/design/skills/ui-geometry/scripts/check-fit-browser.mjs radii`. Isolated 32/48px squares at 25% yield 8/12 across collector and observer, 8px stays 8. Test frames, rows, hosts and segments at their own sizes. A 64×32 box at 25% must distinguish 16/8 axes and report the scalar limitation.
- [ ] #392 Run `node --test plugins/design/skills/ui-geometry/scripts/fit.test.mjs`. At R = 16, K = 1.75 and depth 3 accept 11.28 on a continuous track and 11.85 with a separate 1px border. Reject 13 there. Keep round 8/5 passing and 8/6 failing. Flag a binding floor, unknown paint or unmeasured K for visual review.

## Implementation plan

### Step 1: Measure logical edges and resolve corner axes
level: L2

#### Do
For #390 and #391 update `scripts/collect.js` to select a known text side from label and icon placement or a documented hint, use that side’s padding plus border and omit ambiguous label measurements. Resolve px and % axes before capping across all collector and `scripts/observe.js` paths. Keep both scripts standalone. Document specimen hints and scalar limits in `references/fit.md`. Create `scripts/check-fit-browser.mjs` with optional local Playwright as in `scripts/observe.mjs`, local HTML from the issue examples, named cases and assertions on collected values, fits and observations.

#### Verification
Run `node plugins/design/skills/ui-geometry/scripts/check-fit-browser.mjs edges radii` with local Chromium. Require 20px shared slots and 8/12px proportional radii. Detect the changed height and unequal axes.

### Step 2: Keep host measurements separate from nominal grid values
level: L2

#### Do
For #389 and #392 use the same host’s raw depth, height, segment and radii for checks in `scripts/fit.mjs`. Keep `unborderL` for nominal inference. Carry matched parent and child shape data and explicit border paint evidence from `scripts/collect.js`. Document optional metadata in `references/fit.md`. Apply §5 of `references/equations.md` only on supported opt-in pairs, using b = 0 for continuous paint or the visible border width, p = depth − b and r′ = R − b − c(K)p. State the round assumption on absent evidence and request visual review on uncertain, floored or unmeasured cases. Add the corresponding data to `scripts/fit.test.mjs` and rendered hosts to the browser runner.

#### Verification
Run `node --test plugins/design/skills/ui-geometry/scripts/fit.test.mjs` and `node plugins/design/skills/ui-geometry/scripts/check-fit-browser.mjs hosts`. Check 26/5 for both round hosts, both opt-in radii and failures for 22px height and an incorrect round correction.

### Step 3: Prove the compact fit on a fixed page grid
level: L1

#### Do
For #383 add the worked 28/12/16px fit in `references/fit.md` linked to §4. Derive 8px text inset independently of radius, 6px vertical space, 4px gap, 20px slot, 11px glyph, 14px centre and 7/27px bordered padding. Extend the browser runner with a text button, icon button, inline label and divider, prefix, trailing unit and native select. Measure content and slot rectangles separately from glyph ink. Sample native appearance and decoration in the first animation frame after insertion.

#### Verification
Run `node plugins/design/skills/ui-geometry/scripts/check-fit-browser.mjs compact`. Confirm the #383 matrix including keyboard selection, short and long options, and rejection of the isolated 2px caret shift.

## Constraints
Keep presets, default derivation and primary-specimen tie rules. Use only local pages and an existing Playwright Chromium installation for rendered checks. Missing browser support cannot count as a pass. Keep the compact numbers illustrative.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: ce482ebafc94
- Changed: see commits
- Commits: 031a3e0 T-1200: Fit rendered controls from their measured edges, slots and corners; e7e96e0 T-1200: record lane T-1200-t1200
- Check: 383 compact check: pass
- Check: 389 fit.test.mjs bordered/borderless hosts: pass
- Check: 390 edges: pass
- Check: 391 radii: pass
- Check: 392 opt-in corners: pass
- Follow-up: note: export SDLC_BASE_SHA=ce482eba.. -> notes.md
- Follow-up: note: the 1200-solo-L2 report says nothing is committed, but commit... -> notes.md
- Follow-up: decide: the desktop ArrowDown assertion in the compact check also passes... -> notes.md
