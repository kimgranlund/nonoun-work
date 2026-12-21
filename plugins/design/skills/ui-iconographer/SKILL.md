---
name: ui-iconographer
description: Draw, refine, audit and document custom UI icons as a coherent family. Use for icon family specifications, authoring briefs, construction grids, detail tiers from micro symbols to editorial illustrations, Apple app icons, Icon Composer layers, SVG glyphs, toolbar or navigation symbols, optical sizing, uneven weight, fuzzy small icons, Bézier construction, spacing against type, icon proof sheets and design-system icon registries. Route logo strategy, stock icon lookup and button behaviour alone elsewhere.
---

# UI Iconographer

Treat a set of icons like a typeface. A reader must recognise the action, distinguish it from its neighbours and find it again at a glance. The smallest real use gets the deciding vote.

## Establish the family first

Load the current family record, reference drawings and decisions before drawing. For a new kit or an audit, use [the family process](references/family.md) and [a reusable record](references/family.template.json). For an addition, resolve family → role → size → state → individual exception. Use the [drawing brief](references/brief.template.md) to carry the revision, available neighbours, intended meaning, likely confusion and smallest-size failure test. Keep proposals distinct from accepted rules. Check optical compensation, counter-space, Bézier construction and scaling independently.

## Choose the job

- **Grids and optical sizes.** Use [Grid and optical sizing](references/grid-and-size.md) to choose a construction grid, fit keylines and set size-specific redraws. For a visual example, run `node scripts/grid-study.mjs > /tmp/radio.html` from this directory and open it at 100% zoom. Compare all eight drawings of the same radio.
- **Apple app icon.** Use [Drawing Apple app icons](references/apple-app-icons.md) for platform canvases, system masks, layer preparation, appearances and handoff. Verify the current Apple templates and test on the requested targets. Keep platform assets separate from command glyphs.
- **One glyph.** Use two trusted neighbours when available. If only one exists, state that limit. Sketch the distinguishing gesture, make the SVG and prove it in its slot. Keep the rest of the set intact.
- **Family audit.** Inventory live uses and sources. Sort by apparent weight, size and meaning. Trace an outlier from its rendered pixels back to its source before redrawing anything.
- **New set.** Establish a small reference group first. Include a straight, a round, a diagonal, an open curve, a dense symbol and a solid if needed. Agree on these before extending the vocabulary.
- **System handoff.** Connect approved drawings to the rendering code, catalogue and checks. Keep proposed artwork separate from shipped artwork. For a review-only request, report decisions and evidence without editing the product.

## Read the room

1. Find the consuming controls, typography, token definitions, existing SVGs, sprites, masks and icon fonts. Trace any generators. Record each slot's rendered dimensions, alignment, colour inheritance, accessible name and relevant states. Respect existing licences and attribution.
2. Write a one-line brief per missing meaning. Name the action, the object or gesture that suggests it, and its nearest likely confusion. Check the user's terminology and the actual domain object. Distinguish a verb such as rewind from a destination such as previous track. Keep familiar conventions where they improve recognition.
3. Take the project's viewBox, cap, join, stroke, corner character, filled exceptions, keylines, sizes and direction rules from accepted examples. Separate measured facts from choices. When starting fresh, propose the smallest workable set of rules and state the assumed display size. Never import a case study's numbers by default.

## Draw and fit

Read [Drawing and spacing](references/drawing.md) for construction, optical corrections and pixel calculations.

1. Begin with the skeleton and largest counter. Remove details until one more removal would change the meaning. Test the silhouette without its label. For alternatives vary a specific idea, such as an open return versus a closed loop.
2. Set the straight stems and reference curves together. Construct paired icons from shared geometry. Match negative space, terminals, tangents and apparent weight. Keep deliberate irregularities that clarify the subject.
3. Fit long runs at the critical output size. Preserve axes, curve tension and working gaps. Compare sidebearings against real type and the adjacent control. Keep hit area, layout box and painted bounds distinct.
4. Separate the family reference from each optical size. Compare the same drawing at a common height, in its smallest real slot and wherever another control reuses it. Record which paths change weight, which keep the original and how the renderer selects them. See [sizing a master](references/drawing.md#size-a-master-for-a-real-slot).
5. If a symbol fails small, simplify a size-specific drawing before thickening the entire family. Record where the alternate takes over.

## Prove the change

- Present current, trial and an accepted neighbour at actual CSS size first, side by side on identical surfaces. If no current exists, say so. Use real project controls for interaction. For static inspection use plain specimens. Never simulate a functioning control with a lookalike.
- Follow with enlarged views on the same scale. Show construction lines, endpoints, handles, radii and the ink without guides. If two versions seem identical, verify the source and rendered crops, register them on the same origin and show a difference overlay. Drop duplicates. State the exact edit and the tradeoff it buys.
- Check the smallest and typical sizes at 100% zoom, light and dark, and the project's relevant pixel densities. Inspect selection, hover, focus, disabled and directional variants in the app. Verify names and keyboard access on the owning control. Report which checks actually ran.
- Choose **adopt**, **keep** or **revise** for each trial. Prefer the existing drawing when the change loses clarity or produces no visible improvement. Separate your recommendation from the user's approval.

For an offline proof, run the following from the skill directory with Node.js. Replace the example input with the project's own drawings using the [proof format](references/proof.md).

```sh
node scripts/proof.mjs references/noise-icons/catalogue.json caret-base caret connector patch clasp > /tmp/icon-proof.html
node scripts/proof.mjs --overlay references/noise-icons/catalogue.json undo-heavy undo > /tmp/icon-diff.html
```

Open the HTML at 100%. Omit the IDs on the first command to inspect the complete teaching set. The proof is a drawing aid. Confirm the final runtime CSS and rasterisation separately.

## Deliver

Supply the requested artwork or review, a concise account of what changed and why, and the proof at the target size. For a reusable set follow [Registry and release](references/registry.md). Route the same approved geometry to the application, downloads and documentation. Keep construction graphics out of production.

For a worked instrument family, see [NOISE Markings](references/noise-icons/study.md). Use its optical decisions to reason about a project, and its specific drawings only when appropriate.
