# Offline proof

## Generate a proof

Run from this skill's folder with Node.js 22 or later. Save the output outside the skill. No package install or server is needed.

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

The optional IDs set the order. Use --overlay with exactly two IDs that share the same box and size to compare registered vector outlines. The first drawing appears in orange, the second in blue and shared ink looks dark. This overlay compares geometry. Use paired raster captures for CSS and pixel changes. For a trial, give the current drawing, candidate and neighbour distinct IDs and the same target height. For different contours at different sizes give one entry [several drawings](#give-one-icon-several-drawings), or use separate entries to overlay them. Compare native-size ink first. Read the enlargements as geometry. The long side of each enlarged view fits 184 CSS px before responsive scaling.

## Give one icon several drawings

One ID can hold several drawings, each for its own sizes. Put them in `drawings` and leave `paths` out of the entry. The entry keeps `id` and `size`.

```json
{
  "title": "Reading light by size",
  "icons": [{
    "id": "arch",
    "size": 16,
    "fallback": "open",
    "drawings": [
      {"name": "plain", "sizes": [11, 12], "paths": [{"d": "M5 25V16C5 9.925 9.925 5 16 5S27 9.925 27 16V25", "stroke": 3}]},
      {"name": "dot", "from": 16, "below": 24, "paths": [{"d": "M5 25V16C5 9.925 9.925 5 16 5S27 9.925 27 16V25", "stroke": 2}], "dots": [[16, 20, 2.5]]},
      {"name": "open", "from": 24, "paths": [{"d": "M5 25V16C5 9.925 9.925 5 16 5S27 9.925 27 16V25", "stroke": 2}], "dots": [[16, 20, 1.5]]}
    ]
  }]
}
```

- **Limits.** `sizes` lists exact sizes in CSS px. A range has `from`, which is included, and `below`, which is not. Here 24 px takes `open` and 23.9 px takes `dot`. Leave out `from` for every smaller size, or `below` for every larger one.
- **Other sizes.** `fallback` names the drawing for sizes that no drawing covers, here 13 px. Only the fallback may go without limits of its own.
- **What stops the proof.** Two drawings for one size, an open space beside a range without a fallback, limits without paths, or an asked size that has no drawing. The message names the ID and the sizes. Two exact sizes with a space between them are separate slots, and that is allowed.
- **What the proof shows.** `--size 24` takes the drawing for 24 px, and without it the `size` of the entry decides. The reference row takes its own drawing for `referencePx`, so that size needs one too. Both names and their limits stand under the ID.
- **What a drawing holds.** `box`, `step`, `paths`, `dots` and `guides` belong to each drawing. `group` and `note` may stand in the entry for all of them.

[The camera example](examples/camera-by-size.json) has two drawings. Below 20 px its lens is one filled dot, from 20 px a ring with a small filled centre. The 20 px is an example and no advice. Find your own limit by [testing both sides](grid-and-size.md#decide-where-a-master-changes).

```sh
node scripts/proof.mjs --size 19 references/examples/camera-by-size.json > /tmp/camera-19.html
node scripts/proof.mjs --size 20 references/examples/camera-by-size.json > /tmp/camera-20.html
```

## Put icons beside real type

Add `typeSpecimen` to a catalogue and the proof starts with the drawings at real size beside real type. A catalogue without it gives the same proof as before. This one adds a row to the reading light below. Save it beside a font file named `product-font.woff2`, or change the name.

```json
{
  "title": "Reading light",
  "typeSpecimen": {
    "font": {"family": "Product Sans", "file": "product-font.woff2", "weight": 500, "size": 13, "letterSpacing": 0, "lineHeight": 20},
    "rows": [{
      "label": "Reading light",
      "current": "arch", "trial": "arch-low", "neighbour": "shelf",
      "slots": [[24, 24], [40, 32]], "target": [32, 32],
      "correction": "The dot moves down.", "keptFixed": "The arch and the line weight."
    }]
  },
  "icons": [
    {"id": "arch", "size": 16, "paths": [{"d": "M5 25V16C5 9.925 9.925 5 16 5S27 9.925 27 16V25", "stroke": 2}], "dots": [[16, 18, 2]]},
    {"id": "arch-low", "size": 16, "paths": [{"d": "M5 25V16C5 9.925 9.925 5 16 5S27 9.925 27 16V25", "stroke": 2}], "dots": [[16, 20, 2]]},
    {"id": "shelf", "size": 16, "paths": [{"d": "M5 9H27M5 23H27", "stroke": 2}]}
  ]
}
```

- **Font.** `file` is a TrueType, OpenType, WOFF or WOFF2 file, found from the folder of the catalogue. Give `size`, `letterSpacing` and `lineHeight` in CSS px. `weight` picks the weight of a variable font. A font file with one weight shows that weight whatever you write.
- **Rows.** `current`, `trial` and `neighbour` are drawing IDs. Leave out `current` for a new meaning and the page says so. The text is your label, then H, O, x and the digits. `slots` holds two different boxes in CSS px, `target` the size of the area that reacts. `correction`, `keptFixed` and `note` are optional text.
- **Read it in this order.** First the row without guides, at 100% zoom. Then two drawings in one slot, which tells you about the drawing. Then one drawing in two slots, which tells you about the space. Then the same drawings on a selected surface, which is a sample and not a control. Below that, an overlay of current and trial comes before the enlarged drawings when both share the box and the size.
- **Guides.** Five checkboxes show the baseline, x-height, cap height, slot and target. The three type lines are measured from the loaded font.
- **If the font did not load**, a red message above the rows names it, and the type lines stay off. Without a script the message says that the font was not checked. The page checks that the file loads. It does not check that the font has every letter of your label, so look for a letter that differs.

The font is written into the page. Its licence decides who may get the file, so read it before you send or publish a proof.

A proof cannot answer everything. Look at the raster at 1x and at 2x yourself, because the page shows only the density of your screen. A proof also does not show that a product uses the drawing. Check that [in the product](registry.md#production-checks).

### Worked examples

[The examples](examples/catalogue.json) need a font of yours. Copy the catalogue out of the skill and put the font beside it as `your-font.ttf`.

```sh
mkdir -p /tmp/icon-examples
cp references/examples/catalogue.json /tmp/icon-examples/catalogue.json
cp /path/to/product-font.ttf /tmp/icon-examples/your-font.ttf
node scripts/proof.mjs /tmp/icon-examples/catalogue.json > /tmp/icon-examples/proof.html
```

| Row | What it shows |
|---|---|
| Close, 14 px | An open sign stays as it is. The thicker trial is not a filled version, and the selected surface shows the state with the same drawing |
| Messages, 16 px | An object is filled and keeps its three openings |
| Calendar, 16 px | A small drawing beside the large one scaled down to the same size |
| Typography and Lexicon, 18 px and 32 px | Two trials with letters inside icons. The small and the large drawing are judged apart. See [letters inside an icon](drawing.md#letters-inside-an-icon) |

The letter trials are published under the MIT licence, which the proof prints. They are not approved, and nobody has tested what people read in them.

## Catalogue format and construction guides

For a first proof, save this JSON as `icons.json` in your work folder. Add one object per glyph to `icons`. From the skill folder run `node scripts/proof.mjs --size 16 icons.json > proof.html`, replacing both filenames with paths into your work folder. Open the HTML at 100%. Keep production data in the project’s registry.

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

- Required fields are title, icons and, per drawing, a unique id, size in CSS pixels of height and a nonempty paths array, or [several drawings](#give-one-icon-several-drawings). The default `box` is [32, 32] starting at (0, 0). For a square the default `step` is width / 32. Provide an explicit step in drawing units for rectangles or to preserve an existing grid. Use at most 128 grid intervals per side.
- Supply path data in `d`. A positive `stroke` is a width in drawing units. The starter’s 2 units on a 32-unit square give 1 CSS px at 16 px. For an inline specimen use the same viewBox and paths, `width="16" height="16"`, `fill="none"`, `stroke="currentColor"`, `stroke-width="2"` and round caps and joins (the defaults in the proof). For solids omit `stroke` in JSON. Optional `rule` accepts nonzero or evenodd. Filled dots use [cx,cy,r]. For an outlined circle, use two semicircular arc segments in a stroked path. Resolve transforms and styles before export.
- For a centred dashed keyline, set `guides.keyline` to an object such as `{"shape":"rect","width":20,"height":16}` in drawing units. Use `ellipse` with equal dimensions for a circle. Guides appear only on the construction plate.
- Optional guides contain points [x,y], handles [anchorX,anchorY,controlX,controlY] and radii [cx,cy,edgeX,edgeY]. Derive them from the same source as the path. The proof does not infer handles or check path topology. Omit missing data. The centre axes are layout references.
- Optional group and note give a role, decision or comparison question. Use plain text. The tool emits static HTML, with one small script only for a type specimen. Verify fonts, clipping, actual pixel origin, accessible names and interaction in the consuming application.
