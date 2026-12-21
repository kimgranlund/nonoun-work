---
id: T-1210
issue: 545
title: "design: G15 Check rendered material edges, shadow layers and inspected artwork"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1210-t1210
worktree: ../nonoun-work.worktrees/T-1210-t1210
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Verify that necessary boundaries remain visible and inspected artwork keeps its source colours on the actual ground, at intended size.

## Context
Sources: #384, #393, #394

The guidance in `plugins/design/skills/ui-materials` describes paint declarations that may disappear or alter other layers after compositing. Chromium 159 reproduced all three cases offline. Set `PW` to an existing local Playwright project with Chromium as described in `plugins/design/AGENTS.md`.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #384 In #384 What would you like to see, replace only `--contact` with `none`, then with a transparent shadow. Place a #888 track on a white page and a #888 panel.
- #393 Use #393 Steps to reproduce with forced colours inactive and active, sampling each edge and interior. Also emulate increased contrast separately.
- #394 Follow #394 Alternatives you tried on white and black grounds. Filter a red and transparent image, then its parent with `filter:none` on the image, then neither.

## Expected
- #384 Compare layers independently and review each functional pair on its immediate ground.
- #393 Keep essential edges visible without changing geometry or consuming the focus indicator.
- #394 App-selected mono affects ordinary media and controls while artwork under colour inspection retains source fidelity.

## Actual
- #384 The construction checklist reads computed layers but omits this isolation test. The first override computed to `none`, the second kept the two other shadows at unchanged 32 × 32 bounds. Track and panel both sampled RGB 136 grey.
- #393 `line-and-mono.md` maps inset rings to CanvasText. Both shadows became `none` in forced colours. The first edge matched white canvas, the fallback stayed black. Both remained 32 × 32. Shadows survived increased contrast alone.
- #394 The mono table treats all media alike. Either filter turned red into RGB (54,54,54) on both grounds. The unfiltered sample stayed (255,0,0). Transparent pixels showed the chosen ground.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #384 `node plugins/design/skills/ui-materials/scripts/check-paint.mjs "$PW" layers` toggles edge, contact and cast separately with stable sibling layers and bounds. Reject an embedded `none`, accept whole-list `none`. Report actual-size light and dark crops with composited colours for track/panel, fill/empty and adjacent jack parts across supported states. Flag the invisible track by pair, scheme and state even when the page sample passes.
- [ ] #393 `node plugins/design/skills/ui-materials/scripts/check-paint.mjs "$PW" edges` shows distinct edge pixels on a field and overlay in normal, increased contrast and forced colours. Bounds stay fixed and Tab shows an independent focus ring. Removing the fallback loses the boundary in forced colours.
- [ ] #394 `node plugins/design/skills/ui-materials/scripts/check-paint.mjs "$PW" mono` leaves the decorative copy grey, opaque inspected pixels red away from guides and transparent pixels matching each ground. Toggle bounds and compare source exports byte-for-byte if supported. Filtering the parent fails despite clearing the child filter.

## Implementation plan

### Step 1: Measure the composed pixels in one local browser fixture
level: L2

#### Do
Create `plugins/design/skills/ui-materials/scripts/check-paint.mjs` with named cases and an all-cases default. Resolve Playwright from its first argument. Build synthetic pages using #384, #393 and #394, capture at device scale 1 and decode screenshot PNGs via browser canvas. Compare sampled pixels, computed layers and bounding rectangles. Write crops and a pair report to a fresh temporary folder. Cover armed, connected and disabled states where supported. Register the browser-only reason in `scripts/check-design.sh` SKIPS.

#### Verification
`node plugins/design/skills/ui-materials/scripts/check-paint.mjs "$PW"` passes all cases and reports the output folder. Inspect the crops at 1× and verify each deliberately broken variant fails its corresponding assertion.

### Step 2: Update material recipes and the review checklist
level: L1

#### Do
In `references/lighting.md` show transparent inactive slots versus a whole declaration of none (#384). Extend `references/composition.md` with page and panel review, ui-colors criteria for functional marks and visual judgement for relief. In `references/line-and-mono.md` show a forced-colours system edge using a reserved border or separate inset pseudo-element and keep exterior focus separate (#393). Exempt inspected content and ancestors from app greyscale and separate comparison grounds and guides (#394). Align `references/construction.md`, `references/terms.json`, the composition table and `SKILL.md` checks and summaries.

#### Verification
`node plugins/design/skills/ui-materials/scripts/check.mjs` passes including boxes and forcedMarks negative controls. Compare the recipes to the browser results and confirm ordinary media still uses greyscale and forced colours retain a separate edge.

## Constraints
Keep the fixture offline and generic. Respect user colour preferences and fixed geometry. Avoid blanket forced-colour overrides, product-specific paint choices, new contrast thresholds and changes to ui-colors. Keep the existing static checks independent of Playwright. G4, G6 and G15 each touch `scripts/check-design.sh`. Limit the change to this skill’s entries and keep the other registrations when integrating.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 469de294ea9e
- Changed: see commits
- Commits: 95ee3fc T-1210: Check rendered material edges, shadow layers and inspected artwork; 05b14e5 T-1210: record lane T-1210-t1210
- Check: 1 (#384) `check-paint.mjs "$PW" layers`: pass
- Check: 2 (#393) `check-paint.mjs "$PW" edges`: pass
- Check: 3 (#394) `check-paint.mjs "$PW" mono`: pass
- Check: 4 Step 1 verification (all cases): pass
- Check: 5 Step 2 verification: pass
- Follow-up: note: the red control for each case is the missing worked example in the... -> notes.md
- Follow-up: note: check-paint.mjs is not in scripts/check-design-browser.sh; the... -> notes.md
