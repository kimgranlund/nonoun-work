# Which variants can the family supply?

Start with resolved family rules for the intended use. Keep the existing static paths for a family without axes. A request for a new variant needs explicit support. The [capability record and worked resolver](../scripts/icon-axes.mjs) include a rectangular frame and a separate pickup study. The table gives the settings for these two examples. The cut in this study sets no policy for other pickups.

## Resolve the request

| Axis | Family capability and default | Restrictions |
| --- | --- | --- |
| Optical size | 12 through 48 CSS px, default 16 | Use named pickup masters. The frame scales from the same box. |
| Weight | 2 or 3 source units, default 2 | The pickup and solid frame only admit 2. |
| Grade | Continuous from 0 to 1 extra source unit, default 0 | Only the outline frame interpolates. |
| Fill | Outline by default or a named solid | The solid frame has no hole and requires grade 0. The pickup stays outlined. |
| Motion | Static only, including reduced motion | Reject animation requests. |

Pass `resolveVariant(capabilities, id, request)` an explicit CSS size and the desired axes. Record the named master, interpolation, declared fallback with its reason or unsupported result. Do not clamp unsupported values. Add roundness, width, slant, detail, two-tone, direction or motion states only with a declared domain, allowed combinations and matching masters. For motion include a reduced-motion alternative. Undeclared options are unsupported here.

The [existing selector](proof.md#give-one-icon-several-drawings) takes the compact pickup from 16 up to 24 CSS px and the windowed one from 24. Below 16 the declared fallback reuses compact because the extra window would crowd the cab. Its missing contour rules out interpolation. The cut follows the CSS slot. A 16 px slot on a 2× device still takes compact.

## Prove correspondence before blending

Check contour count and order, winding, start landmark, command types, unique point roles and sequence. Matching point counts can conceal a shifted start. Even an [exact split](icon-curves.md#insert-a-crown) in one master breaks correspondence. Stop on missing landmarks or discrete alternatives. Never insert points or drop a window to force a match.

## Supply your own masters

For a continuous weight, put the two endpoint drawings in the icon's `masters` array, lighter first. Give the weight axis a finite increasing range and use grade 0. This example requests the midpoint.

```js
import {capabilities, resolveVariant} from './scripts/icon-axes.mjs'

function petal(x) {
  return [{id:'edge', nodes:[
    {role:'base', op:'M', xy:[4,24]},
    {role:'tip', op:'C', xy:[4,x,x,4,27,5]},
    {role:'heel', op:'Q', xy:[26,24,16,25]}
  ]}]
}
const family = {
  axes:{...capabilities.axes, weight:{kind:'continuous', range:[100,500], default:100}},
  icons:{leaf:{advance:30, anchor:[15,16], masters:[petal(12),petal(8)]}}
}
const decision = resolveVariant(family,'leaf',{weight:300})
// decision.paths[0].d is M4 24C4 10 10 4 27 5Q26 24 16 25Z
```

For discrete weights and continuous grade, use `masters:{2:[light,heavy]}` for weight 2, with the pair at grades 0 and 1. Keep the advance and anchor fixed on the icon record. The resolver checks both drawings even at an endpoint. It moves every coordinate linearly, including Bézier controls. Each contour starts with one absolute move (`M`). Use absolute lines (`L`), quadratic curves (`Q`) or cubic curves (`C`) with controls before the endpoint in SVG order. Closure is implicit. Name each landmark by its meaning, independent of position. The resolver trusts those names.

Use one simple outer contour followed by any openings, wound the other way. The [vector check](icon-geometry.md) flattens curves for measurement at 0.001 source unit tolerance. The resolver checks crossings, containment and winding at both ends and the requested position. It refuses more than 4096 flattened points. `opening` is the smallest width or height of the openings' bounding boxes. Set a positive `minOpening` to require that span. A narrow throat can be smaller. Inspect fine gaps at the intended size and sample other weights separately.

The sample's `square-frame` profile also fixes the endpoint rectangles and alignment. At weight 2 and grade 0.5 the opening runs from 6.5 to 25.5 in both directions. The outer edges stay at 4 and 28. Across both weights the counter stays at least 16 units wide. The centre anchor stays at (16,16) and advance stays 32 units. A new shape needs its own counter and alignment checks.

Run `node --test tests/icon-axes.test.mjs tests/icon-family-blend.test.mjs` from the skill directory. The tests exercise the corners, quartiles, middle and both sides of the optical changes. `axisTrial()` returns each sampled decision and paired 1× and 2× SVG exports. Check those rasters at the same CSS size in the product before adopting a drawing. The vector checks alone cannot establish recognition or pixel fit.
