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

The first row uses each icon’s `size` or the requested `--size` in CSS px. A path with both `stroke` and `nativeStroke` uses the latter only at the named target height. Supply a positive top-level `referencePx` to add a second row at the common height using base strokes. Both enlargements and the overlay use the first row’s weights. A match at the reference size can coexist with a meaningful difference in the first row. The output lists source units and the resulting nominal CSS stroke.

The tool also accepts the generated NOISE Markings v2 registry directly. See [the case study](noise-icons/study.md#proof-the-registry) for its format and reading order.

The optional IDs set the order. Use --overlay with exactly two IDs that share the same box and size to compare registered vector outlines. The first drawing appears in orange, the second in blue and shared ink looks dark. This overlay compares geometry. Use paired raster captures for CSS and pixel changes. For a trial, give the current drawing, candidate and neighbour distinct IDs and the same target height. For different contours at different sizes use separate entries. Compare native-size ink first. Read the enlargements as geometry. The long side of each enlarged view fits 184 CSS px before responsive scaling.

## Catalogue format and construction guides

Adapt a copy of your drawings to this JSON shape. Keep production data in the project's registry. Here is a 24-unit example for a new file.

```json
{
  "title": "Reading light",
  "icons": [{
    "id": "arch",
    "group": "trial",
    "box": [24, 24],
    "size": 28,
    "step": 2,
    "paths": [{"d": "M4 18V12C4 7.58 7.58 4 12 4S20 7.58 20 12V18", "stroke": 1.6}],
    "dots": [[12, 15, 1.5]],
    "guides": {
      "points": [[4,18],[4,12],[12,4],[20,12],[20,18]],
      "handles": [[4,12,4,7.58],[12,4,7.58,4],[12,4,16.42,4],[20,12,20,7.58]]
    },
    "note": "Compare the air on both sides of the dot."
  }]
}
```

- Required fields are title, icons and, per drawing, a unique id, box [width, height] starting at (0,0), size in CSS pixels of height, step in drawing units and a nonempty paths array. Use at most 128 grid intervals per side.
- Supply path data in d. Set stroke to the positive width for a line. Optional cap and join default to round. Omit stroke for a solid. Optional rule accepts nonzero or evenodd. Filled dots use [cx,cy,r]. For an outlined circle, use two semicircular arc segments in a stroked path. Resolve transforms and styles in the source before export.
- For a centred dashed keyline, set `guides.keyline` to an object such as `{"shape":"rect","width":20,"height":16}` in drawing units. Use `ellipse` with equal dimensions for a circle. Guides appear only on the construction plate.
- Optional guides contain points [x,y], handles [anchorX,anchorY,controlX,controlY] and radii [cx,cy,edgeX,edgeY]. Derive them from the same source as the path. The proof does not infer handles or check path topology. Omit missing data. The centre axes are layout references.
- Optional group and note give a role, decision or comparison question. Use plain text. The tool emits static HTML. Verify fonts, clipping, actual pixel origin, accessible names and interaction in the consuming application.
