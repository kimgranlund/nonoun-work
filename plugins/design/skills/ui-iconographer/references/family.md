# Establish an icon family

Use a family record to carry design decisions between authors. Start with the project's own contract. When it lacks one, copy [the empty record](family.template.json) to the project's design source or a review folder. Keep one record per independently governed family. A small extension to a mature family can use a short equivalent note. Separate observations, proposals and approvals throughout.

To turn decisions into testable values, [resolve drawing rules](icon-rules.md). To try one change across two sizes, [replay the pickup study](pickup.md). To work from your own named paths, [prepare a family edit](author.md).

## 1 · Define what the reader needs

Inventory the actual surfaces, their owners and their renderers. For each job record a verb or noun, the likely confusion, visible text and accessible name, required states, direction in RTL, smallest and common size, background and pixel density. Trace the path from source to painted pixels. A 16-unit stroke in a 256-unit square at 11 px paints 0.6875 px. A filled wedge has no comparable stroke. Record role and silhouette before drawing conclusions from either number.

Classify each use independently. Choose the size bands from real placements, including the size where one drawing must give way to another. Pick the least detail that still conveys its distinguishing gesture. These levels are working vocabulary. A typographic glyph can depict any of them.

| Decision | Options | What to fix across the set |
|---|---|---|
| Role and detail | [micro symbol, symbol, glyph, icon, detailed icon, pictogram, spot illustration, editorial illustration](grid-and-size.md) | what survives at the smallest size, how many parts or relationships are necessary |
| Mark | monoline, modulated line art, solid, reversed or knockout, mixed | nominal stem, terminal cut, dot size, join, positive and negative versions |
| Colour and layers | one ink, duotone, layered vector | foreground and secondary roles, overlaps, layer order, monochrome fallback |
| Projection | frontal, angled, oblique 2.5D, isometric, perspective | axes, foreshortening, camera, extrusion depth, projected circles |
| Composition and material | symmetric, asymmetric, sculptural 3D, matte clay, frosted glass | pivot, light direction, bevel, translucency, contact shadow and silhouette on both grounds |
| Behaviour | static, state change, feedback animation, live data | trigger, endpoints, duration, interruption, still print and reduced-motion fallback |

Monoline drawing uses a uniform nominal width. A duotone uses two tone roles. Layers describe construction. A spot illustration describes a use. Treat these as compatible choices. Test a small silhouette before allocating extra detail, surfaces or animation. If the medium loses the distinctions, supply a simpler companion drawing.

For each step up in detail, name the information gained. A connection might progress from a live dot to a plug, a socket and plug, a routing diagram and finally a scene explaining the patch. At each step down, remove the least useful detail first. Keep enough information to tell connected from disconnected without relying on colour alone.

## 2 · Calibrate a reference row

For a new UI family start with the [32 × 32 grid](grid-and-size.md#default-grid). For an established family copy its measured defaults into the starter record. Choose accepted examples of a flat, round, diagonal, open curve, crowded counter and solid. Include a troublesome pair. Pin source revisions and comparable use sizes. When starting fresh, make this test row first and label it provisional. Compare it against real type and controls in both polarities. Capture the geometric box, slot, ink bounds and target independently. Fix the raster origin to the same device-pixel phase for controlled tests, then check actual layout origins in the product.

## Keylines, angles and projection

Derive a few dimensioned keylines from that row. Define an ordinary stem and a smallest usable gap, cap and join rules, terminal projection, inner and outer radii, and the size of a dot. Define positive and negative examples. Prefer a small angle vocabulary per gesture. Specify axes for navigation, tapers, projected objects and radial steps separately. Measure slopes on straight runs from horizontal. Handles follow tangents. Preserve organic and data contours. Record precision, tolerance and exceptions. Avoid turning convenient grid increments into constraints on every shape.

For example, compare a 45° chevron and a 30° wedge. A 15° increment accommodates both. Restrict each gesture to the angles it needs. Sixteen equal stops use 22.5° around a full dial. A conventional isometric drawing uses a vertical and two axes at ±30° to horizontal. Each solves a different problem.

## 3 · Run four passes on every drawing

| Pass | Diagnose | Edit and verify |
|---|---|---|
| Optical compensation | A circle looks smaller than a square. A point pulls the silhouette. Crossings and acute joins accumulate ink. Reversed art blooms on dark ground. | Test overshoot and undershoot against flats. Shift visual mass within a fixed advance. Keep working pivots fixed. Trim a diagonal, thin a junction locally or try a small ink trap where output fills the corner. Compare the untouched form first. Reject a visible notch that harms the silhouette. Test a polarity grade at stable spacing only if there is evidence. |
| Counter-space | Inspect the enclosed counter, aperture, throat between parts, external negative shapes and left and right sidebearings. Include cap extensions, joins, dots and overlapping silhouettes. | Open the tightest gap, cut back a terminal, increase an internal radius or drop a detail. Repeat the icon between flat and round neighbours. Test H, O, x, digits and the real label on both sides. Fix a consistent error in the drawing or slot. Reserve kerning for a particular pair. |
| Bézier craft | Identify extrema, inflections, sharp corners and tangencies. Inspect the inner contour as closely as the outer. | Use economical nodes with deliberate on-curve points and off-curve handles. G0 joins positions, G1 aligns tangent direction, G2 also matches curvature where defined. C1 matches derivative vectors. Collinear handles alone can still leave a bump. Check with a curvature comb or enlarged silhouette. Use exact primitives for circles. Review mirrored handles, winding and joins after expansion. |
| Size and variation | Inspect the smallest, ordinary and display masters. Decide which features can change continuously. | Separate optical size, weight, grade and fill. Document units and allowed combinations. Check interpolation at the ends, quartiles, centre and axis corners. Match contour count, ordering, direction, starts, node types and semantic point correspondence. Check that counters stay open throughout. Use an intermediate master for a local failure or a discrete alternate when detail or topology changes. |

Consult [drawing calculations](drawing.md) for arc handles, tangents, spacing and pixel fitting. A typographic master is a source drawing. An instance is the result at selected axis coordinates. Weight changes stroke mass. Grade adjusts darkness while preserving the advance. Optical size can change detail and spacing. Fill can switch a contour to a silhouette. Only expose the combinations the family supports. OpenType `opsz` has a point-size convention. An SVG hand-tuned for CSS pixels can use named, discrete sizes. Do not promise variable-font behaviour with a collection of SVGs.

For a moving mark, draw the still endpoints first. Give the host one trigger and a rule for a second event mid-transition. Verify the resting state at the smallest size, with motion reduced and with colour removed. A live meter follows its signal. A static status mark can communicate the result without continuous movement.

## 4 · Turn the decisions into an authoring brief

Start with the family defaults. Apply the role, use size, state and documented individual exception in that order. If two decisions conflict at the same level, return to the reference row. Pin the source record and version for each addition. Give the next author the resolved subset, two accepted neighbours with paths when available, the confusable action, a gesture to preserve and one failure condition. Keep draft rules visibly provisional. Reuse a shared part or transform where possible. Review it in every affected drawing after a change.

Use the [brief template](brief.template.md) for a handoff. For a structured record, copy `entryTemplate` into the project registry under the drawing's ID. Leave the template blank. Retain unknowns as open questions and label assumptions. The JSON is a starting point for projects without an existing schema.

- Record stable drawing IDs in `referenceRow`. A drawing can exercise more than one feature. Leave unavailable anchors empty.
- Put the common box, step and keylines in `defaults`. For each optical master specify cell counts, exact sizes or ranges, overrides, the critical gap and a failure test. Derive cells from box / step only when both axes divide exactly. Keep [platform app icons](apple-app-icons.md) on their own templates.
- List the family's permitted choices in `taxonomy`. Use `roles` for recurring combinations and `masters` for source drawings at specific sizes. Record supported ranges or discrete choices in `axes`. Declare units for each.
- In `defaults.sizing` describe the comparison size, stroke units, selection rule, dot sizes and fallback. List actual SVG dimensions in `slotPx`, hit area in `targetPx` and other display sizes in `reusePx`. In `opticalOverrides` record the affected part, size, value, unit and reason. Pin a before/after reference. Track each consumer’s revision and verification separately in `adoption`.
- In `reviews` give each size and state of a drawing its own line. `change` takes the result of [the decision before drawing](workflow.md#decide-what-to-change), "keep the original" included, and `reason` says what you compared and why. `correction` and `keptFixed` hold the one edit and what it left alone. Put numbers with their unit in `measured` and the reviewer's two notes in `seen`. `recognition` stays open until [people have answered](workflow.md#prove-the-change). In `filledVersion` say whether a filled drawing makes sense and why. List checks in the product that nobody has run yet in `openChecks`.
- In `exceptions` name the affected drawing, the rule it departs from and why. Keep proof evidence and the decision status with each change. When the family revision changes, revisit any entry that inherits a changed rule.

See the [worked record](noise-icons/family.example.json) and [brief for a new addition](noise-icons/study.md#brief-for-a-new-addition). The family record points to drawing IDs. Feed the actual drawing catalogue to the [proof tool](proof.md).

## 5 · Decide, record and maintain

Proof the family at a common size and in native slots, then enlarge with keylines, nodes and a registered difference. Test both themes, densities, real state changes and reduced motion. Verify names on owning controls. Choose keep, adopt or revise with evidence. A reviewer can approve a new drawing without changing a family rule. If the same exception recurs, propose a rule revision and reproof affected neighbours. Carry approved changes into the [registry](registry.md). Regenerate consumers from the approved source and compare IDs, geometry, accessible names and output. Keep pending trials out of releases.

## Before changing a shared part

Pass the complete set of editable drawings to [`affected(library(parts), drawings, change)`](../scripts/icon-parts.mjs). Give `change` the ID and revision being replaced. Each drawing records `id`, `master`, `state` and ordered `instances`. Review each matching combination once. A direct pin takes precedence over a nested one. A missing revision or a cycle stops the preview and names the part.

Explicit `instances` take precedence over catalogue `parts`. When expanding a wheel from `parts`, the catalogue must supply its revision. The bicycle template supplies wheel placements and radii only.

Try `wheelTrial()` in the [pickup study](pickup.md). The pickup and bicycle use two wheels each. The bus uses an axle. The van is a detached comparison in this trial, even though its original shares the construction. Add a drawing to the returned `drawings` and call `wheelTrial(drawings, extraParts)` with any additional component definitions. Check `affected` before accepting new pins. The preview leaves stored revisions and explicit radii alone.

## Review by size

After proofing, add an optional `decision` field to each row in `reviews`. Keep `change` for the proposed edit. Use one row per positive `sizePx` and state. The blank starter row can stay pending with no size. Older entries with no row decisions keep their drawing decision. When adding decisions, fill every row.

Set the drawing’s `decision` to the first verdict present in this order, regardless of row order.

1. `revise` if any size needs another pass.
2. `pending` if any trial still awaits review.
3. `adopt` if at least one trial replaces the original and the rest stay as they are.
4. `keep` if all originals stay.

In the [loop drawing entry](examples/loop.json), the gap stays open at 24 px (`keep`) but closes at 16 px (`revise`). Set the drawing to `revise` and change only the smaller size.

From the skill folder run `node scripts/decisions.mjs references/examples/loop.json` to check and print the drawing decision and reviews. Give it one drawing entry or a family file to check its `entryTemplate`. A drawing verdict of `keep` here conflicts with `reviews[1].decision`.

## Sources

- [IBM UI icons](https://www.ibm.com/design/language/iconography/ui-icons/design/) and [IBM illustration](https://www.ibm.com/design/language/illustration/overview/) cover construction and depiction.
- [Glyphs drawing](https://glyphsapp.com/learn/drawing-good-paths), [spacing](https://glyphsapp.com/learn/spacing) and [master compatibility](https://handbook.glyphsapp.com/interpolation/outline-compatibility/) guide outline work.
- [Material Symbols](https://developers.google.com/fonts/docs/material_symbols) illustrates a specific axis implementation. [OpenType optical size](https://learn.microsoft.com/en-us/typography/opentype/otspec184/dvaraxistag_opsz) defines the typographic scale.
