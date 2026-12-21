# Drawing and spacing

## Establish a line of type

Set the most common icons in a row beside a real label, a capital H, a round O, lowercase x and the digits used in readouts. Use the actual font file, weight, tracking and line height. Wait for the font to load. Mark the baseline, x-height, cap height, ascenders and the visual middle of the label. A centred line box can leave a drawing high relative to the lowercase letters.

Set a square, circle, vertical, chevron and a dense control in equal cells. Mark the live area, straight keylines, optical centre and permitted overshoots. Use the stable neighbours as the reference for blackness and size. Try a slight overshoot on circles and sharp tips that look small next to a flat top. Inspect the result at reading size. Record the correction in source units.

Compare the white before, within and after each shape. The gap beside a pointed arrow can look larger than the same distance beside a wall. Use alternating pairs, then swap sides. Move the glyph inside its cell for a consistent sidebearing error. Change the gap token for a repeated layout error. Reserve a pair adjustment for an exceptional lockup. A hub, pivot or dial axis can be a better alignment origin than the centre of an asymmetric bounding box.

## Draw curves like a type designer

- Mark extrema, inflections, joins and intended corners. For each smooth bowl begin with anchors at top, right, bottom and left. At left and right extrema use vertical handles. At top and bottom extrema use horizontal handles. Split again only when it improves control.
- On a cubic from P to Q the first control sets the departure at P. The last control sets the arrival at Q. Align the two handles on either side of a smooth join along one tangent in opposite directions. Their lengths control tension independently. Equal lengths give matching speed for equally parameterised segments. Check for a flat spot or bump even when the tangents agree.
- For a circle use an arc or circle primitive. A cubic quarter turn of radius r starts at (r,0), with controls (r,k·r) and (k·r,r), and ends at (0,r). Here k = 4/3 × tan(π/8) ≈ 0.552285. This is an approximation. For a softer shoulder move handles in pairs and recheck the counter.
- Keep intentional corners explicit. At a tangent between a straight and an arc, the radius is perpendicular to the straight. Trim hatching by intersection. For a vertical at x through a circle centred at (a,b), its endpoints lie at y = b ± √(r² − (x − a)²). Account for caps and the painted rim.
- Mirror endpoints, controls and dots together. For a pair on axis a, x′ = 2a − x. A reflected SVG arc needs its sweep reversed. Inspect both ends of a reversed path, especially where markers or compound fills depend on direction.

## Weight is a relationship

Start with the family's nominal stroke. Check painted edges as well as centre lines. A round cap extends by half the stroke beyond its endpoint. Two facing round ends separated by d leave d − w of air for equal width w. Two parallel stems also need room for both inner half-strokes. When a counter closes, move the stems, shorten the terminals or remove a redundant line first.

A diagonal crossing, crowded dot, tight turn or doubled contour can make a light stroke look heavy. Look for stacked copies, a fill under a stroke, inherited CSS, transformed groups, non-scaling strokes, a mask cropped to its ink or an icon font at another weight. Isolate one stem and measure it against the neighbour before changing the master. For filled symbols compare mass, internal gaps and the space outside the silhouette. Aim for the same rhythm. Equal ink coverage across unrelated symbols can spoil recognition.

## Fit the rendered pixels

For a uniformly scaled drawing, let s be displayed CSS width divided by viewBox width, multiplied by device pixel ratio. Include any extra transform. For aspect-preserving fit use the limiting dimension and include the resulting inset. A stroke w paints w × s device pixels. The centre of an axis at x lands at origin + x × s in device pixels. Include fractional layout positions, translations and zoom. Check the rendered transform for nested and non-uniform scales.

For integer thickness, place centred odd strokes on half pixels and even strokes on whole pixels. Fit filled edges to whole pixels. Fractional strokes cannot have both edges on whole pixels. Balance the antialiasing across the pair. Avoid rounding each Bézier point or forcing crispEdges on curves.

A 24-unit icon with a 1.6-unit stroke shown at 28 CSS px paints 1.867 device pixels at 1×. A stem at 12 lands at 14 with an integer origin. Moving it half a pixel by habit would blur it. At 2× the stroke is 3.733 pixels. Inspect both renderings before changing a shared path.

## Test one hypothesis at a time

| Symptom | Isolate | Try |
|---|---|---|
| Toolbar arrows seem heavier | Same glyph raw, in mask, in button | Fix scaling or a repeated stroke at the renderer first |
| A ring looks small | Compare its top and bottom to a square | Allow measured round overshoot |
| A corner looks pinched | Inspect the inside contour at target size | Open the join or reduce local density |
| A return looks lumpy | Show the skeleton and tangent at the turn | Shorten the long handle and inspect the adjacent segment |
| A play triangle looks left-heavy | Compare the mass to the pause bars | Shift the triangle within its slot |
| Two actions read alike | Hide labels and inspect the pair | Change the identifying gesture before adjusting detail |

For a subtle change, capture both glyphs at the same pixel origin, dimensions, scale and state. Overlay common ink in a dark neutral, removed ink in one colour and added ink in another. Label the colours. Inspect the difference at native resolution before enlarging without smoothing. A zero delta warrants checking for cached assets, aliases pointing to one drawing or an edit below raster resolution.
