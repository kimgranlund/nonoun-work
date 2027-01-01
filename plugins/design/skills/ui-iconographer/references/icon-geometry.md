# Measure a resolved drawing

Use the [proof catalogue](proof.md) to choose the optical master by displayed CSS size. For multiple drawings, validate the catalogue entry with `checkDrawings(entry)`, then take `pick(entry, cssSize).drawing` from `scripts/proof.mjs`. Supply the selected source revision and peer fields. Measure the same drawing at each density. A changed contour or fitted stroke belongs to the size decision. Extra device pixels only change the sample grid.

Run `node --test tests/icon-geometry.test.mjs` in the skill. For a project, import the functions in a Node module.

```js
import { measureIcon, compareIcon } from './scripts/icon-geometry.mjs'

const drawing = {
  id:'wheel', revision:1, name:'compact', family:'Transit study', state:'rest',
  role:'part', style:'outline', construction:'round', box:[32,32],
  circles:[{cx:16,cy:16,r:3,stroke:2}]
}
const report = measureIcon(drawing, {
  cssSize:16, deviceScale:2, origin:[16,16], pixelOrigin:[0,0],
  symmetry:{axis:'x',at:16},
  probes:[{id:'opening',from:[13,16],to:[19,16]}]
})
const review = compareIcon(report, [], [
  {id:'opening',metric:'minGap',unit:'source',min:4,tolerance:0}
])
```

## Geometry input

Pass flattened, opaque, monochrome geometry. Unsupported paint or path features throw. Supply no markup, inherited paint, transforms, masks, filters or clip paths. Apply component transforms first. The native box starts at zero and defaults to the proof's 32 by 32. The report records the centred uniform fit. Each device coordinate is the native coordinate times `scale` plus `offset`. The square slot starts at `pixelOrigin`, the fractional device pixel phase on each axis in [0,1). Its side is at most 1024 device pixels.

- `paths` use SVG path data in `d`. Use M L H V Q C A Z, absolute or relative. Move again after closing. Separate arc flags with spaces and use equal positive radii with zero rotation. Omit stroke for nonzero or evenodd fills (`rule`). Use simple contours with no coincident cancelling edges. For a positive `stroke`, set `cap` to `round` or `square` and `join` to `round` or `bevel`. Both default to `round`. Other styles such as butt caps and miter joins throw. A positive `nativeStroke` replaces `stroke` only when `size` equals the CSS target.
- `dots` are filled [x,y,r] triples. `circles` take cx, cy, r and optional stroke. Materials outside this subset require separate inspection. The geometry digest binds the native box, ordered effective paths including their original path strings, caps and joins, circles and dots. A spelling change can alter the digest without changing pixels.
- `target` records the revision, master name, state, transform, probe coordinates and renderer settings. Keep the full report with the [drawing review](drawing.md). This is local measurement evidence. Verify browser paint and recognition independently.

## Reading the report

`vector` measures source units before viewport clipping. Bounds are [left,top,right,bottom] and footprint is [width,height]. Round strokes use segment rectangles and disks. For square caps or bevel joins, the renderer connects perpendicular stroke sections along the path. Square caps extend each open end by half the stroke width along its tangent. A bevel connects the outside edges at a turn. Round ends and joins use disks. Closing with Z joins the last segment to the first. A line back to the starting point alone leaves two caps. The same painted shapes supply bounds, probes and raster coverage. Circle primitives use exact radial sections. Arc and Bézier chords approximate centre lines within `tolerance` (default 0.001 source units, up to 4096 chords per curve). The tolerance bounds centre line error only. Check tight bends and stationary tangents with finer settings and a browser. This numerical setting is independent of the family rule tolerance. Avoid tangent probes where small contour errors can move an intersection far along the probe.

Distributions are raw samples. Stroke widths count once per stroked path or circle. Straight runs contribute angles in degrees modulo 180 and zero curvature. Arcs and circles contribute reciprocal radius. Béziers contribute tangent angles and absolute curvature in inverse source units at parameters 0, 0.25, 0.5, 0.75 and 1. Stationary samples have null curvature and no tangent. Check `degeneracies`. Each subpath or primitive counts as one contour. Nodes count move and explicit segment endpoints, excluding controls, implicit closes and circle primitives. Handle lengths alone produce no warning.

`raster` reports CSS distances relative to the slot. The scanline renderer integrates horizontal coverage at eight evenly spaced row midpoints per device pixel by default (`samples` from 1 to 64). It unions ink before sampling. `alpha` holds row-major coverage with device dimensions `width` and `height`. Bounds include full pixels with any coverage. `inkRatio` divides accumulated coverage by slot area. The centroid weights pixel centres by coverage and subtracts the alignment origin (box centre by default). Empty ink has null bounds and centroid. `quadrantAir` estimates clear CSS square pixels around the origin in top left, top right, bottom left, bottom right order. Counters are four-connected clear regions away from the edge. `counters` gives their device pixel counts. The default ink threshold is 0.5 inclusive. A counter can disappear at one density.

Probe one designed opening at a time, horizontally or vertically from ink to ink. Mark intentional joins with `junction:true` or omit them. `minGap` is the least clearance across the declared openings only. A merged span gives zero. Missing endpoints, multiple intervening spaces or no applicable probes leave the minimum null. Raster probes use the containing device row or column and thresholded pixel edges. Inspect a marginal result at adjacent sample positions.

A declared x or y coordinate measures the unmatched fraction after reflection, using 128 equally spaced source sections and separately the device alpha grid. The raster result requires an axis on a device pixel edge or centre. Omit symmetry if unknown or use `'intentional'` for deliberate asymmetry.

## Review limits

Pass only resolved required rules into `compareIcon`. Include an ID, metric, unit, tolerance and minimum or maximum (`min`, `max`). Use `minGap` in source units, `counterCount` in counts (`count`), or raster `symmetry` and `inkRatio` as ratios (`ratio`). Null measurements stay unresolved. Only a value outside a supplied limit including tolerance is a breach. Separately, an ink ratio outside the range of at least two compatible peers is unusual. Peers must match family, role, style, construction, state, master name, target, registration and sampling settings. Neither result approves a drawing.
