# Authoring guide

Units are SVG user units, one per CSS pixel at natural size. The y axis points down. An SVG has a `viewBox` and no fixed width, so the page that shows it sets its size.

## Specs

A complete flow chart:

```json
{
  "kind": "flowchart",
  "title": "Watering the plants",
  "desc": "The soil is tested every morning, and the plants get water only when it is dry.",
  "nodes": [
    { "id": "test", "label": "Test the soil" },
    { "id": "dry", "label": "Dry?", "shape": "decision" },
    { "id": "water", "label": "Water", "hi": true },
    { "id": "done", "label": "Until tomorrow", "shape": "terminal" }
  ],
  "edges": [
    { "from": "test", "to": "dry" },
    { "from": "dry", "to": "water", "label": "yes" },
    { "from": "dry", "to": "done", "label": "no" },
    { "from": "water", "to": "done" }
  ]
}
```

An unknown key or a wrong value stops the figure with a message that names the place and the fix. Every text is written as text: markup in a label shows up as characters.

Both kinds:

| Key | Holds |
|---|---|
| `kind`, `title`, `desc`, `nodes` | needed |
| `subtitle`, `notes` | a line under the title; a list of lines at the bottom |
| `edges` | `from` and `to` (a node id, or a side such as `store.left`), and optionally `label` and `hi` |
| `gap` | `[across, along]`, each from 40 to 400: the space between boxes |
| `minWidth` | the least width of a box |
| `allow` | accepted findings: [checks](#checks) |

A node has an `id`, a `label`, and optionally `sub` (one smaller line or a list of them) and `hi` (drawn in the accent colour). Mark one path or one box, not half of the figure.

A `diagram` puts boxes on a grid. A node needs `at`, its `[column, row]` from 0, and can cover more cells with `span`, `[columns, rows]`. `layers` are bands across the figure (`label`, `rows`), and `groups` are dashed frames around boxes (`label`, `nodes`). An arrow leaves on the side that faces the other box.

A `flowchart` finds the places itself:

- `shape` is `step` (the default), `terminal` for a start or an end, `decision`, or `io` for something handed over.
- `lanes` (`id`, `label`) say who acts. With lanes every node needs its `lane`.
- `direction` is `TB`, from top to bottom, or `LR`, from left to right. `minLane` is the least width of a lane.
- The rank of a node, its row or column, follows from the arrows. `rank`, from 0, sets it by hand.
- An arrow to an earlier step goes back around the outside. Which arrow counts as going back depends on the order of `nodes`, so list them in reading order.

When two arrows run into each other, name their sides, raise `gap`, or change the order of the nodes.

## Modules

A module exports `build({ g, s })`, which returns `s.doc(width, height, title, desc, elements)`. It needs no import. It can export `allow` as well.

```js
export function build({ g, s }) {
  const curve = [[60, 200], [120, 60], [280, 60], [340, 200]], t = 0.5;
  const p = g.cubic_point(curve, t), along = g.mul(g.unit(g.cubic_d1(curve, t)), 90);
  return s.doc(400, 260, "A tangent", "A line that touches a curve at its highest point.", [
    s.text([30, 36], "A tangent", "fig-title"),
    s.curve(curve),
    s.line(g.sub(p, along), g.add(p, along)),
    s.mark(p),
    s.text([p[0], p[1] + 26], `(${g.pt(p)})`, "fig-label-sm", "middle"),
  ]);
}
```

Compute every position and every number in a label; do not type a result. When the figure claims something ("the line touches the curve"), test it in the module and throw when it is false, as the example with the three rounds does.

The kit `s`. A point is `[x, y]`, a box `r` is `[x, y, width, height]`, a cubic is four points:

| Call | Draws |
|---|---|
| `text(point, words, class, anchor)` | a label; `anchor` is `start`, `middle` or `end` |
| `box(r, lines, { hi, shape, id })` | a box with centred lines, in the four shapes of a flow chart |
| `region(r, name)` | a dashed frame with a name |
| `connect(r1, r2, { hi, label })` | a straight arrow between two boxes |
| `arrow(a, b, { hi, label, target })` | a straight arrow; `target` is the box it must reach |
| `elbow(points, { hi, target })` | an arrow through points |
| `line(a, b, class)`, `curve(cubic, class)`, `path(d, class)` | lines and curves |
| `anchor(p)`, `control(p)`, `mark(p)`, `circle(p, radius, class)` | a point on a curve, a control point, the point the figure is about, any circle |
| `rect(r, class, radius)` | a plain area, which the checks do not treat as a box |
| `textWidth(words, class)` | the estimated width of a label |

The geometry `g`, all in [geom.mjs](../scripts/geom.mjs) with a comment on each function:

| For | Functions |
|---|---|
| Points and vectors | `add` `sub` `mul` `lerp` `dot` `cross` `length` `unit` `normal` `similarity` `rect_edge` |
| A cubic | `cubic_point` `cubic_d1` `cubic_d2` `curvature` `comb` `split_cubic` `arc_length` `cubic_extrema` `arc_quarter` `line_cubic` |
| Quadratics | `quadratic_point` `quadratic_to_cubic` `cubic_to_quadratics` |
| Joins and handles | `join_continuity` `endpoint_curvature` `handle_crossing` `handle_tensions` |
| Closed shapes | `bounds` `signed_area` `contour_direction` `point_in_contour` `holes` `thickness` `find_overlaps` `outline_distance` |
| Numbers in labels and paths | `fmt` `fixed` `pct` `grouped` `pt` `path_cubic` `polyline` |

## Style

A style file holds only what differs from [the default](../assets/style.json):

```json
{
  "font": "Georgia, serif",
  "tokens": {
    "dark": { "accent": "#7ad0a0", "leaf": "#9ccc65" },
    "light": { "accent": "#1f7a4d", "leaf": "#4c7a1f" }
  },
  "classes": {
    "fig-label": { "font-size": "15px" },
    "fig-leaf": { "fill": "none", "stroke": "leaf", "stroke-width": "2" }
  }
}
```

- `tokens` are colours, `#rrggbb`. A new one needs a value in `dark` and in `light`.
- `classes` start with `fig-`. `fill` and `stroke` name a token or are `none`; `stroke-width`, `stroke-dasharray`, `stroke-linejoin`, `stroke-linecap`, `font-size` (in `px`) and `font-weight` are the only other properties.
- Modules use classes, never colours.

The SVG follows `prefers-color-scheme` of the reader's system. A page with its own switch for dark mode does not change a figure shown with `<img>`.

## Checks

| Rule | Finds |
|---|---|
| `title`, `desc` | a missing title or description |
| `off-canvas` | a label, box or arrow tip outside the canvas |
| `label-overlap` | two labels on each other |
| `box-overlap` | two boxes on each other |
| `label-over-box` | a label across the edge of a box |
| `dangling-arrow` | an arrow tip more than 4 units from its target |
| `edge-through-box` | an arrow through a box |
| `contrast` | text under 4.5:1 or a line under 3:1, in dark or in light |

To accept one finding, add an entry to `allow` in the spec, or export `allow` from the module:

```json
[{ "rule": "label-over-box", "match": "'Gate'", "reason": "the name sits on the frame on purpose" }]
```

`match` is a part of the message that only this finding has. An entry without a reason, one that fits several findings, and one that fits none are errors, so an exception goes away with its cause.

## Limits

- Label widths are estimated at 0.55 of the font size for each character. In one browser short words came out up to 10 percent wider. Capitals, wide letters, Chinese, Japanese and Korean text and emoji are wider still. Look at the figure when a label is close to something.
- Arrows that run side by side are not spread out evenly, and two can share a stretch where there is no other room.
- A label of an arrow stands on a small ground in the background colour. It can cover part of another arrow that passes there, and no check reports it.
- A box can be crossed by an arrow label or an arrow when a chart is crowded; the check reports it and does not repair it.
- An arrow in a module without `target` is not tested for a loose end, and curves, lines and plain areas are not tested against the canvas.
- A group frame is the rectangle around its boxes. Another box in that rectangle looks like a member.
- An arrow cannot start and end at the same box.
