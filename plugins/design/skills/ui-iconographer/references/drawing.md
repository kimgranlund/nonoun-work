# Drawing and spacing

## Establish a line of type

Set the most common icons in a row beside a real label, a capital H, a round O, lowercase x and the digits used in readouts. Use the actual font file, weight, tracking and line height. Wait for the font to load. Mark the baseline, x-height, cap height, ascenders and the visual middle of the label. The [type specimen of the proof](proof.md#put-icons-beside-real-type) prints this row and its first three lines. A centred line box can leave a drawing high relative to the lowercase letters.

Set a square, circle, vertical, chevron and a dense control in equal cells. Mark the live area, straight keylines, optical centre and permitted overshoots. Use the stable neighbours as the reference for blackness and size. Try a slight overshoot on circles and sharp tips that look small next to a flat top. Inspect the result at reading size. Record the correction in source units.

Compare the white before, within and after each shape. The gap beside a pointed arrow can look larger than the same distance beside a wall. Use alternating pairs, then swap sides. Move the glyph inside its cell for a consistent sidebearing error. Change the gap token for a repeated layout error. Reserve a pair adjustment for an exceptional lockup. A hub, pivot or dial axis can be a better alignment origin than the centre of an asymmetric bounding box.

## Draw curves like a type designer

- Mark extrema, inflections, joins and intended corners. For each smooth bowl begin with anchors at top, right, bottom and left. At left and right extrema use vertical handles. At top and bottom extrema use horizontal handles. Split again only when it improves control.
- On a cubic from P to Q the first control sets the departure at P. The last control sets the arrival at Q. Align the two handles on either side of a smooth join along one tangent in opposite directions. Their lengths control tension independently. Equal lengths give matching speed for equally parameterised segments. Check for a flat spot or bump even when the tangents agree.
- For a circle use an arc or circle primitive. A cubic quarter turn of radius r starts at (r,0), with controls (r,k·r) and (k·r,r), and ends at (0,r). Here k = 4/3 × tan(π/8) ≈ 0.552285. This is an approximation. For a softer shoulder move handles in pairs and recheck the counter.
- Keep intentional corners explicit. At a tangent between a straight and an arc, the radius is perpendicular to the straight. Trim hatching by intersection. For a vertical at x through a circle centred at (a,b), its endpoints lie at y = b ± √(r² − (x − a)²). Account for caps and the painted rim.
- Mirror endpoints, controls and dots together. For a pair on axis a, x′ = 2a − x. A reflected SVG arc needs its sweep reversed. Inspect both ends of a reversed path, especially where markers or compound fills depend on direction.

**Insert an editable crown.** On a 32-unit board, `M4 24 C4 8 20 8 28 24` has y′ = 96t − 48. Its sign changes from negative to positive at t = 0.5, the top in SVG. The parameter t measures progress through the formula, which can differ from the fraction of arc length travelled. Take midpoints of adjacent points, repeat on the resulting row and repeat once more. Reading down the left and up the right gives `M4 24 C4 16 8 12 13 12 C18 12 24 16 28 24`. Verify the [unchanged outline](icon-curves.md#insert-a-crown) before making any optical edit.

**Isolate a bump.** At a smooth join keep the untouched handle fixed and move the other along the opposite ray. At a line keep the line fixed and slide the control along its extension. Leave a corner’s handles independent. In `M4 24 C4 16 10 12 16 12 C19 12 26 16 28 24` both sides travel right at (16,12). Try `C22 12 26 16 28 24` for the second segment. The [join study](icon-curves.md#check-a-connected-join) shows how this changes the turn and what to judge at 16 and 32 px.

On request or for a particular uneven shoulder across sizes, [compare the two handles of one cubic](icon-curves.md#compare-a-shoulder-across-sizes). Unequal proportions alone call for no change.

## Letters inside an icon

A letter in an icon has to work as a letter and has to sit well in the space that holds it, such as a page or a key. Judge the two apart.

- Mark the letter's own baseline and the edges of the space that holds it. The centre of the icon is often not the centre of that space.
- Compare the outer margins, from the letter to those edges, separately from the inner space of the letter. Move the letter for uneven margins. Redraw it for a cramped inner space.
- For a cramped inner space try the height of the crossbar before the line weight. A lower bar opens the triangle of an A and shortens the legs below it, so check both.
- Judge the small and the large drawing each at its own size. Say whether the change belongs to the small one, the large one or both. A shift that helps the small drawing can put the large one off centre.
- Change one thing and write down what stayed fixed.

The [worked examples](proof.md#worked-examples) hold two trials. In the small Lexicon book, drawn for 18 px, the centre is at 9 px. A line of 1 px there covers two half pixels at 1x and looks soft. At 9.5 px it covers one whole pixel, so the spine may move. The wider left page then has room for a taller A with a lower bar. In the large book, drawn for 32 px, a line of 2 px at 16 px already covers two whole pixels, so the spine stays in the centre and only the A changes. In the Typography trials the ends and directions of the returning curve stay fixed, and only its two handles get longer.

## Stroke junctions

Inspect the painted silhouette where a stroke meets another contour. A round cap extends half a stroke width beyond its endpoint. If it protrudes past a shoulder, it leaves a small bump or spur. Separate subpaths each have their own caps, even inside a single SVG path. Changing the line join only affects connected segments.

- **Smooth continuation.** Place the incoming centreline on the receiving curve where both share a tangent. At equal width, the rim contains the round end and the outer edges flow together. A tangent match gives a common direction. Still check for a sudden change of curvature.
- **Deliberate branch.** For a T or Y junction, bury the terminal inside the receiving ink or trim its expanded outline to the boundary. Keep the inside corner open. With unequal widths, check both offset edges. A centreline match alone can leave a shoulder. Unioning paths preserves any protrusion already in the silhouette.
- **Proof.** Hide the grid. Inspect the outer contour and the inside wedge enlarged, then check both polarities at the smallest slot. Confirm the exported outline preserves the join.

In the [24 px radio](radio.svg), the antenna used to start at (4, 8.5), above the rim’s centreline. Its 0.75 px cap poked through. For the quadratic corner B(t), find the point where the vector to the fixed tip (17, 1) is parallel to B′(t). The new start is approximately (3.62532, 9.06856). Only the base moves. Repeat the construction for each optical master.

## Weight is a relationship

Start with the family's nominal stroke. Check painted edges as well as centre lines. A round cap extends by half the stroke beyond its endpoint. Two facing round ends separated by d leave d − w of air for equal width w. Two parallel stems also need room for both inner half-strokes. When a counter closes, move the stems, shorten the terminals or remove a redundant line first.

A diagonal crossing, crowded dot, tight turn or doubled contour can make a light stroke look heavy. Look for stacked copies, a fill under a stroke, inherited CSS, transformed groups, non-scaling strokes, a mask cropped to its ink or an icon font at another weight. Isolate one stem and measure it against the neighbour before changing the master. For filled symbols compare mass, internal gaps and the space outside the silhouette. Aim for the same rhythm. Equal ink coverage across unrelated symbols can spoil recognition.

## Size a master for a real slot

Make three comparisons before changing the family.

1. **Common reference.** Hold the drawing height, backdrop, origin and nominal weight constant within a class. Compare perceived footprint, white channels, terminals and balance. Keep exceptional fills or heavier roles identified. A centred keyline is a target for apparent extent. Allow the tips and curves to cross it when that improves the match.
2. **Intended use.** Measure the actual SVG or mask viewport inside the slot. Separate the hit area, available space and painted bounds. For a uniformly scaled box of height H drawn at h CSS pixels, a target width t CSS pixels takes `w = t × H / h` source units. Use the effective scale if the width constrains the fit. For example, 1.25 px on a 24-unit box at 20 px takes 1.5 units. Set t from successful neighbours. One pixel is only one possible choice. Select the master by displayed CSS size. Use device density to inspect the result.
3. **Reuse.** Place the icon in a different actual consumer. Resolve its size rule again. Compare the expected base weight, a fitted weight and a redrawn contour where necessary. Keep positions stable when a state changes. Record any change of silhouette or negative space as an optical master. A change of ink at fixed spacing can be recorded separately as a grade.

For mixed artwork, fit only the designated paths. Judge filled silhouettes by their edges, mass and channels. Check dot centres and radii independently. A smaller stroke can open a counter while oversized pins still clog it. Where a line touches a ring, preserve the tangent and paint order. Inspect joins after rounding coordinates and after export. Enlarge the selected instance with its weights frozen so the diagnostic view cannot accidentally select another master.

## Fit the rendered pixels

For a uniformly scaled drawing, let s be displayed CSS width divided by viewBox width, multiplied by device pixel ratio. Include any extra transform. For aspect-preserving fit use the limiting dimension and include the resulting inset. A stroke w paints w × s device pixels. The centre of an axis at x lands at origin + x × s in device pixels. Include fractional layout positions, translations and zoom. Check the rendered transform for nested and non-uniform scales.

For integer thickness, place centred odd strokes on half pixels and even strokes on whole pixels. Fit filled edges to whole pixels. Fractional strokes cannot have both edges on whole pixels. Balance the antialiasing across the pair. Avoid rounding each Bézier point or forcing crispEdges on curves.

On the [default grid](grid-and-size.md#default-grid), a 2-unit stroke shown at 28 CSS px paints 1.75 device pixels at 1×. A stem at 16 lands at 14 with an integer origin. Moving it half a pixel by habit would blur it. At 2× the stroke is 3.5 device pixels. Inspect both renderings before changing a shared path.

## Test one hypothesis at a time

For the two return rows, trace the centreline against a quarter ellipse. Put the origin at the intersection of the normals at the two ends of the turn. With endpoints (0, b) and (a, 0), the reference is (x/a)² + (y/b)² = 1. Compare the middle of the turn along the same ray from the origin. Keep the endpoints and their tangents fixed.

For a circular example set a = b = 8 px. Draw a cubic from (0, 8) to (8, 0) with handles at (h, 8) and (8, h). At halfway the two coordinates both equal 4 + 3h/8. Measure the distance from the origin and compare it with 8 px.

- **Lumpy return.** At h = 6 px the middle lies 8.84 px from the origin, 0.84 px outside. The tightest bend is in the middle.
- **Weak return.** At h = 3 px the middle lies 7.25 px from the origin, 0.75 px inside. The middle flattens and the ends turn sharply.

| Symptom | Isolate | Try |
|---|---|---|
| Toolbar arrows seem heavier | Same glyph raw, in mask, in button | Fix scaling or a repeated stroke at the renderer first |
| A ring looks small | Compare its top and bottom to a square | Allow measured round overshoot |
| A corner looks pinched | Inspect the inside contour at target size | Open the join or reduce local density |
| A return looks lumpy | Show the skeleton and tangent at the turn. The curve swells outside the reference ellipse, with its sharpest turn in the middle of the run | Shorten the long handle and inspect the adjacent segment |
| A return looks weak | Show the same view. The curve runs inside the reference ellipse, looks flat in the middle and turns sharply only where it meets the stem | Keep the endpoints and the handle directions. Lengthen the handles a little at a time and stop before the curve swells |
| A play triangle looks left-heavy | Compare the mass to the pause bars | Shift the triangle within its slot |
| Two actions read alike | Hide labels and inspect the pair | Change the identifying gesture before adjusting detail |

For a subtle change, capture both glyphs at the same pixel origin, dimensions, scale and state. Overlay common ink in a dark neutral, removed ink in one colour and added ink in another. Label the colours. Inspect the difference at native resolution before enlarging without smoothing. A zero delta warrants checking for cached assets, aliases pointing to one drawing or an edit below raster resolution.
