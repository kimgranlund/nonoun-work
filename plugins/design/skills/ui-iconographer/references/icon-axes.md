# Which variants can the family supply?

Start with resolved family rules for the intended use. Keep the existing static paths for a family without axes. A request for a new variant needs explicit support. The [capability record and worked resolver](../scripts/icon-axes.mjs) cover a rectangular frame and a separate pickup study. The cut in this study sets no policy for other pickups.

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

This example supports only closed straight-sided contours for interpolation. It checks each frame endpoint against the specified rectangle before moving corresponding corners linearly. At weight 2 and grade 0.5 the opening runs from 6.5 to 25.5 in both directions. The outer edges stay at 4 and 28. Across both weights the counter stays at least 16 units wide. The centre anchor stays at (16,16) and advance stays 32 units. A new shape needs its own counter and alignment checks.

Run `node --test tests/icon-axes.test.mjs` from the skill directory. The tests exercise the corners, quartiles, middle and both sides of the optical changes. `axisTrial()` returns each sampled decision and paired 1× and 2× SVG exports. Check those rasters at the same CSS size in the product before adopting a drawing. The vector checks alone cannot establish recognition or pixel fit.
