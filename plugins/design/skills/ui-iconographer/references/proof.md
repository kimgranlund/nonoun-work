# Offline proof

## Generate a proof

Run from this skill's folder with Node.js 20 or later. Save the output outside the skill. No package install or server is needed.

```sh
node scripts/proof.mjs references/noise-icons/catalogue.json > /tmp/family.html
node scripts/proof.mjs references/noise-icons/catalogue.json undo redo patch > /tmp/turns.html
node scripts/proof.mjs --overlay references/noise-icons/catalogue.json undo-heavy undo > /tmp/weight.html
```

## Compare sizes

```sh
node scripts/proof.mjs references/noise-icons/catalogue.json caret-base caret connector patch clasp > /tmp/slots.html
node scripts/proof.mjs --size 16 references/noise-icons/catalogue.json connector patch > /tmp/reuse.html
```

The first row uses each icon’s `size` or the requested `--size` in CSS px. A path with both `stroke` and `nativeStroke` uses the latter only at the named target height. The second row uses base strokes at 32 CSS px. Set a positive top-level `referencePx` to match an established comparison size. Both enlargements and the overlay use the first row’s weights. A match at the reference size can coexist with a meaningful difference in the first row. The output lists source units and the resulting nominal CSS stroke.

For a [32 × 32 overlay](grid-and-size.md#default-grid) on existing square sources run `node scripts/proof.mjs --grid 32 references/noise-icons/catalogue.json > /tmp/grid.html`. This changes only the construction grid. Omit the flag to inspect the source grid. The overlay accepts 1 to 128 whole cells per side and leaves keylines, paths, stroke weights and the family reference size unchanged.

For a supplied NOISE Markings v2 registry, `--size 32` selects the optical masters when present. The 24 px reference resolves independently. An `allSizes` master applies to both rows. Earlier v2 files retain their native drawings. See [the case study](noise-icons/study.md#proof-the-registry) for its format and reading order.

The optional IDs set the order. Use --overlay with exactly two IDs that share the same box and size to compare registered vector outlines. The first drawing appears in orange, the second in blue and shared ink looks dark. This overlay compares geometry. Use paired raster captures for CSS and pixel changes. For a trial, give the current drawing, candidate and neighbour distinct IDs and the same target height. For different contours at different sizes use separate entries. Compare native-size ink first. Read the enlargements as geometry. The long side of each enlarged view fits 184 CSS px before responsive scaling.

## Catalogue format and construction guides

Adapt a copy of your drawings to this JSON shape. Keep production data in the project's registry. This starter uses the default 32-unit square, 32 cells per side and 32 px comparison. The real slot is 16 px.

```json
{
  "title": "Reading light",
  "icons": [{
    "id": "arch",
    "group": "trial",
    "size": 16,
    "paths": [{"d": "M5 25V16C5 9.925 9.925 5 16 5S27 9.925 27 16V25", "stroke": 2}],
    "dots": [[16, 20, 2]],
    "guides": {
      "points": [[5,25],[5,16],[16,5],[27,16],[27,25]],
      "handles": [[5,16,5,9.925],[16,5,9.925,5],[16,5,22.075,5],[27,16,27,9.925]]
    },
    "note": "Compare the air on both sides of the dot."
  }]
}
```

- Required fields are title, icons and, per drawing, a unique id, size in CSS pixels of height and a nonempty paths array. The default `box` is [32, 32] starting at (0, 0). For a square the default `step` is width / 32. Provide an explicit step in drawing units for rectangles or to preserve an existing grid. Use at most 128 grid intervals per side.
- Supply path data in d. Set stroke to the positive width for a line. Optional cap and join default to round. Omit stroke for a solid. Optional rule accepts nonzero or evenodd. Filled dots use [cx,cy,r]. For an outlined circle, use two semicircular arc segments in a stroked path. Resolve transforms and styles in the source before export.
- For a centred dashed keyline, set `guides.keyline` to an object such as `{"shape":"rect","width":20,"height":16}` in drawing units. Use `ellipse` with equal dimensions for a circle. Guides appear only on the construction plate.
- Optional guides contain points [x,y], handles [anchorX,anchorY,controlX,controlY] and radii [cx,cy,edgeX,edgeY]. Derive them from the same source as the path. The proof does not infer handles or check path topology. Omit missing data. The centre axes are layout references.
- Optional group and note give a role, decision or comparison question. Use plain text. The tool emits static HTML. Verify fonts, clipping, actual pixel origin, accessible names and interaction in the consuming application.
