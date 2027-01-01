# Three cubic studies

From the skill folder, build the [six drawings](examples/curves.json) with the [offline proof](proof.md#compare-sizes). Each uses a 32-unit square, x right, y down, a 2-unit stroke and left-to-right travel.

```sh
output=$(mktemp -d)
node scripts/proof.mjs references/examples/curves.json > "$output/curves.html"
node scripts/proof.mjs --overlay references/examples/curves.json split-before split-after > "$output/crown.html"
node --test tests/icon-curves.test.mjs
```

## Insert a crown

Keep native circles and arcs intact unless the edit needs a cubic. Skip a split if an existing anchor gives the control you need. For a cubic with coordinates p, a, b, q along the axis of interest, solve

```text
3[(1−t)²(a−p) + 2(1−t)t(b−a) + t²(q−b)] = 0
```

Keep only roots strictly inside (0,1) where the derivative changes sign. A stationary inflection fails this test. For `M4 24 C4 8 20 8 28 24` the y minimum occurs at s = 0.5. Halfway through the parameter interval need not be halfway along the ink.

Replace each adjacent pair A,B by A + s(B−A) to make the next row of the de Casteljau construction.

```text
(4,24)   (4,8)    (20,8)   (28,24)
    (4,16)   (12,8)   (24,16)
         (8,12)   (18,12)
             (13,12)
```

Follow the outside of the triangle from (4,24) through the crown to (28,24). Insert `C4 16 8 12 13 12 C18 12 24 16 28 24` in place of the old cubic. Preserve fractions, direction and any closing command. Record (13,12) as the crown between the rising and falling segments. Check corresponding anchors in other masters before interpolating. A split adds a point even when the outline stays fixed.

Compare the original at t with the left piece at t/s for t ≤ s and the right at (t−s)/(1−s) otherwise. At 101 evenly spaced parameters including both ends, maximum Euclidean error stays below 1e−12 source units for s = 0.5 and 0.27. Moving the left piece’s second control one unit right takes both maxima above 0.44. This checks the construction before export.

Compare exported ink first at 16 px. Look for rounding of fractional controls or a new per-vertex marker at the crown. The overlay can reveal a difference but cannot certify equal geometry.

## Check a connected join

Hold (4,24), (16,12), (28,24) and the entire incoming segment fixed. Only the outgoing control next to the peak moves.

```text
M4 24 C4 16 10 12 16 12 C19 12 26 16 28 24
M4 24 C4 16 10 12 16 12 C22 12 26 16 28 24
```

Sharing (16,12) gives position continuity. Incoming and outgoing unit tangents both equal (1,0), even before the change. Moving to (19,13) would break that alignment. Preserve such a change of direction at an intentional corner.

For signed curvature use (x′y″ − y′x″) / (x′² + y′²)^(3/2) in the same traversal direction on both sides. Report it as unavailable at zero speed. Here a handle of length h gives velocity (3h,0) and y″ = 24, hence 24/(3h)² per source unit. Incoming h = 6 gives 2/27. Outgoing h = 3 gives 8/27 and h = 6 gives 2/27. Whole-unit rounding leaves both exports intact. With fractional handles recalculate after export. Equal lengths work here because the perpendicular accelerations agree.

View both clean rows at 16 and 32 px before enlarging the join. Follow the outer crest and the white opening underneath. The trial pushes the right shoulder outward. Keep the original if the tighter turn preserves clearance beside another mark or the trial brings no visible benefit. Matching curvature alone does not decide the edit.

## Compare a shoulder across sizes

Use this read-only comparison on request or to investigate a visible uneven turn. Look at A in its 16 px slot and B at 32 px before enlarging. Match the rising shoulder from (4,24) to (28,8) in both drawings. Skip the comparison if a smaller master drops it, splits it differently or otherwise lacks a corresponding segment.

In both trials the start handle points up and the end handle points left from its anchor. Travel starts upward and finishes rightward. Only the end control moves. The tangent lines meet at (4,8). Divide each length in source units by its own anchor’s distance to the intersection, 16 at the start and 24 at the end.

| Trial | Path | Lengths | Relative tension |
| --- | --- | --- | --- |
| A | `M4 24 C4 16 20 8 28 8` | 8, 8 | 1/2, 1/3 |
| B | `M4 24 C4 16 16 8 28 8` | 8, 12 | 1/2, 1/2 |

At half scale B has lengths 4 and 6 over spans 8 and 12. Uniform scaling preserves both ratios. Report them as unavailable for parallel or degenerate tangents or a zero span. Keep A’s asymmetry if its later flattening leaves needed space above the shoulder. Different ratios trigger no warning, threshold or automatic adjustment.
