# Grid and optical sizing

Choose the detail tier from the job the drawing has to do. Choose the optical master from the space it actually occupies. A radio in a 16 px button can identify a source. A radio in an article can explain where a signal comes from. Both can use the same antenna, speaker and tuning mark.

![Eight drawings of a portable radio in equal boxes, from a silhouette to an evening broadcast scene](radio.svg)

## Default grid

Draw new UI icons on **32 × 32 cells**. Use `viewBox="0 0 32 32"`, step 1 and centre (16, 16). A 32 CSS px reference makes one unit equal one CSS pixel at 100% zoom. Measure the real slot separately. The grid stays constant when a symbol loses a detail or a glyph needs more air.

- **Draw.** Begin with the largest counter and the silhouette. Fit square, round, wide and tall neighbours to shared keylines. Set the stem from the reference row. Keep fractional coordinates for optical overshoot, Bézier handles and [tangent junctions](drawing.md#stroke-junctions).
- **Fit.** A 2-unit test stem gives 2 px at 32, 1.5 px at 24 and 1 px at 16. At 11 px it gives only 0.6875 px. If a neighbour calls for a full pixel there, try 32 / 11 ≈ 2.91 units for that slot. Recheck gaps and caps. Preserve the base stroke for reuse.
- **Compare.** Proof the actual slot first, then the family reference, then the enlarged resolved ink with and without construction lines. Inspect both polarities at 1× and 2×. Save the reason for any size-specific cut.
- **Adapt existing sources.** Respect a project's explicit grid. To overlay 32 cells on a square master of width H, set the guide step to H / 32. A 256-unit box takes step 8 and a 16-unit box takes step 0.5. Leave the artwork intact. If coordinates must be converted, scale positions, controls, radii, widths, dashes and keylines together by 32 / H, retain fractional values and compare registered renders before adoption.

For non-square artwork, record both dimensions and maintain the aspect ratio. Platform app icons follow their [platform templates](apple-app-icons.md). Pictograms and illustrations may use finer grids when their composition needs one.

## Starting dimensions

The first five drawings share one construction grid. Compare the changes in detail at each size. Each row describes a **square**. Cells count intervals along each edge. The master is the SVG coordinate field. The step is the number of master units per cell. The last two columns describe this study. They set neither platform requirements nor automatic breakpoints.

| Tier | Cells | Master | Step | Sample CSS px | Decision at that size |
|---|---:|---:|---:|---:|---|
| Micro symbol | 32 × 32 | 32 × 32 | 1 | 8 | Preserve one silhouette cue and a counter. Support an ambiguous cue with a label. |
| Symbol | 32 × 32 | 32 × 32 | 1 | 12 | Add one separating feature, here a tuning slit. |
| Glyph | 32 × 32 | 32 × 32 | 1 | 16 | Open the cabinet and fit the aperture and dial against adjacent type. |
| Icon | 32 × 32 | 32 × 32 | 1 | 24 | Separate the parts that distinguish this object from a speaker. |
| Detailed icon | 32 × 32 | 32 × 32 | 1 | 32 | Admit grille slots and feet if the channels survive. |
| Pictogram | 64 × 64 | 512 × 512 | 8 | 64 | Explain the object with grouped shapes. The outline must still work in one colour. |
| Spot illustration | 128 × 128 | 1024 × 1024 | 8 | 128 | Add depth and a received signal while keeping a single subject. |
| Editorial illustration | 256 × 256 | 2048 × 2048 | 8 | 256 | Stage a relationship between receiver, city and transmitter. |

A large wayfinding symbol can stay simple. A small diagram with necessary labels may need a larger placement. Record line treatment, layers, projection, material and motion independently. An [app icon](apple-app-icons.md) has its own platform canvas and recognition tests.

## Build the family record

1. **Construction grid.** Measure the existing drawings first. Record the source box, axis origin, number of intervals and step. For a square of side H with N cells, step = H / N. For a rectangle, set each axis separately and keep square cells when possible. Name any rotated or projected grid. Keep angles, radii, curves and offsets editable between grid lines.
2. **Keylines.** On a shared reference row, fit an enclosing square, a circle, a wide and a tall shape by eye. Record each target as x, y, width, height or centre and radius in master units. Mark baselines, pivots and any protected margins separately. The study’s cyan line follows the cabinet. An antenna can cross it. In another family, use the bounds of the shape that carries most of the visual weight.
3. **Optical corrections.** Start with the straight-sided reference. Compare a round neighbour, a diagonal and a dense drawing at the same apparent size. Increase a round extremum if it looks short. Thin a crowded join locally or open the inside bend before increasing every gap. Measure both sidebearings against the actual label. Save the uncorrected contour, delta in master units, reason and smallest successful proof. Never flatten a curve just to land a handle on the grid.
4. **Pixel fit.** Resolve the master at the actual CSS viewport after padding, scaling and any letterboxing. If H maps to h CSS px, one cell spans h / N CSS px. A desired t CSS px stroke needs t × H / h units. Fit straight edges in device space after including the actual origin and device pixel ratio (DPR). For a centred stroke of integral device width, odd widths centre on half pixels and even widths on integers. For fractional widths compare coverage at both edges. Preserve curves and diagonal rhythm. Inspect the actual raster at 1× and a dense display.

**Worked example.** The 24 px drawing has 32 intervals, so a cell is 0.75 CSS px. Its 1.5 px cabinet outline takes 2 units. Blindly shrinking it to 16 px yields a 1 px stroke but also shrinks the two dials and the gap. The 16 px drawing keeps one dial. At 12 px the cabinet becomes solid and the speaker changes polarity. At 8 px the slit goes away. Those topology changes need separate drawings.

**Existing family.** [NOISE](noise-icons/study.md#compare-the-same-family-three-ways) uses step 8 on its 256-unit native field and step 1 on its 32-unit optical field. Both have 32 cells. The 24 px comparison keeps the native contours except for the [History tangent](noise-icons/study.md#history-at-every-size). Its fitted 11 px chevron takes 23.2727 units for about 1 CSS px. Its 16 px filled Stop retains its native 16-unit field. This ladder leaves both conventions intact.

## Decide where a master changes

- Inventory actual viewports, including reuse inside another control. Test the simplest viable drawing at each. Name the cue that must survive, the narrowest required white channel and the neighbour that sets weight. A one-device-pixel channel at 1× is a useful first test for small parallel runs. Confirm separation by sight in both polarities.
- Compare the same source first. Change weight or spacing at a fixed box if this recovers clarity. Redraw when parts merge, the meaning changes or a counter closes. Test both alternatives either side of each proposed boundary. For discrete sizes list exact slots and the fallback for unknown sizes. For continuous sizes specify inclusive and exclusive endpoints and check the boundary itself. A catalogue can [hold these limits](proof.md#give-one-icon-several-drawings), and the proof then takes the drawing for each size. In [the camera example](examples/camera-by-size.json) the limit of 20 px is only an example. Avoid switching masters as a side effect of a hover transform.
- Record the target size, fallback, grid, keylines, fitted widths, protected gaps, silhouette changes and approved overrides in the [family record](family.template.json). Dots, strokes and solid masses can need different corrections. Use [compatible contours](family.md) before interpolating. Keep topology changes discrete.
- Proof the reference row, real control and enlarged **resolved** instance. Check at rest, reversed, disabled and in motion where applicable. Reject clipping, fused channels, lost cues, shifted pivots and jumps across states. Record untested sizes. Use the [drawing brief](brief.template.md) for the next addition.

## Inspect the examples

Run from the skill directory using Node.js. The HTML works offline. Use 100% zoom in actual size mode. Select any drawing, toggle the full grid and keyline, and compare its true size on two surfaces. The first five reverse ink. The last three retain their own colours. In **Pixel fit**, compare six native SVGs and magnified canvas samples. Switch the sample density between 1× and 2×. The CSS slot stays fixed while each raster buffer changes resolution. The study aligns specimens to whole CSS pixels. Check the actual layout again because a fractional origin can soften an otherwise crisp edge. The last section isolates the app-icon layers.

```sh
node scripts/grid-study.mjs > /tmp/radio.html
node scripts/grid-study.mjs --json > /tmp/radio-tiers.json
node scripts/grid-study.mjs --sheet > /tmp/radio.svg
```

[The generator](../scripts/grid-study.mjs) draws in specimen CSS coordinates and maps each view to its master. The JSON cabinet bounds are x, y, width, height in specimen CSS pixels. Multiply by master / px to get source coordinates. The equal-box sheet compares detail. It cannot establish real-size legibility.
